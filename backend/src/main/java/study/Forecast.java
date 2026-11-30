package study;

import com.fasterxml.jackson.databind.JsonNode;
import java.io.IOException;
import java.nio.file.*;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.util.*;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

/** A projection of stored Python evidence, never a forecast fit. */
final class Forecast {
    private static final LocalDate MARCH = LocalDate.of(2024, 3, 1);
    private static final LocalDate APRIL = LocalDate.of(2024, 4, 1);
    private static final DateTimeFormatter CLOCK = DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss")
        .withResolverStyle(java.time.format.ResolverStyle.STRICT);
    record Point(String timestamp, double actual, double predicted, double residual, double absoluteError) {}
    record Coverage(String model, int rows, String first, String last) {}
    record Slice(String model, String units, String start, String endExclusive,
                 String timestampConvention, String evidence, List<Coverage> coverage,
                 int expectedHours, int missingHours, List<Point> points) {}

    static Slice from(Path directory, JsonNode summary, String model, LocalDate start, LocalDate end) throws IOException {
        var comparison = Comparison.from(summary);
        String chosen = model == null ? comparison.februarySelection() : model;
        if (comparison.models().stream().noneMatch(m -> m.name().equals(chosen))) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unknown model for this run");
        }
        if (start == null || end == null || start.isBefore(MARCH) || end.isAfter(APRIL)
                || !start.isBefore(end) || ChronoUnit.DAYS.between(start, end) > 7) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Choose a March slice of one to seven days; end is exclusive");
        }
        Map<String, TreeMap<LocalDateTime, Point>> traces = new LinkedHashMap<>();
        comparison.models().forEach(m -> traces.put(m.name(), new TreeMap<>()));
        Path csv = directory.resolve("predictions.csv");
        boolean full = Files.exists(csv);
        try {
            if (full) {
                if (Files.size(csv) > 4_000_000) throw new IllegalArgumentException("Oversized prediction export");
                try (var reader = Files.newBufferedReader(csv)) {
                    if (!"timestamp,fold,model,actual,predicted".equals(reader.readLine())) {
                        throw new IllegalArgumentException("Unexpected prediction columns");
                    }
                    String line;
                    int count = 0;
                    while ((line = reader.readLine()) != null) {
                        if (++count > 20000) throw new IllegalArgumentException("Oversized prediction export");
                        // Python's admitted export has five unquoted fields, with no commas in model names.
                        String[] cells = line.split(",", -1);
                        if (cells.length != 5) throw new IllegalArgumentException("Malformed prediction row");
                        if (!"March".equals(cells[1])) continue;
                        add(traces, cells[2], cells[0], Double.parseDouble(cells[3]), Double.parseDouble(cells[4]));
                    }
                }
                TreeMap<LocalDateTime, Point> common = traces.get(chosen);
                for (var m : comparison.models()) {
                    var points = traces.get(m.name());
                    if (points.size() != m.marchSamples() || !points.keySet().equals(common.keySet())) {
                        throw new IllegalArgumentException("Export scoring population disagrees with summary");
                    }
                    double mae = 0, squared = 0;
                    for (var entry : points.entrySet()) {
                        if (!close(entry.getValue().actual(), common.get(entry.getKey()).actual())) {
                            throw new IllegalArgumentException("Models disagree on observed demand");
                        }
                        mae += entry.getValue().absoluteError();
                        squared += Math.pow(entry.getValue().residual(), 2);
                    }
                    if (!close(mae / points.size(), m.march().mae())
                            || !close(Math.sqrt(squared / points.size()), m.march().rmse())) {
                        throw new IllegalArgumentException("Export errors disagree with summary");
                    }
                }
                // The legacy preview must refer to the same selected-model evidence.
                for (JsonNode p : summary.path("trace")) {
                    Point stored = traces.get(comparison.februarySelection()).get(clock(p.path("timestamp").asText()));
                    if (stored == null || !close(stored.actual(), number(p, "actual"))
                            || !close(stored.predicted(), number(p, "predicted"))) {
                        throw new IllegalArgumentException("Preview disagrees with export");
                    }
                }
            } else {
                if (!summary.path("trace").isArray() || summary.path("trace").size() > 48) {
                    throw new IllegalArgumentException("Invalid legacy preview");
                }
                for (JsonNode p : summary.path("trace")) {
                    add(traces, comparison.februarySelection(), p.path("timestamp").asText(),
                        number(p, "actual"), number(p, "predicted"));
                }
            }
        } catch (IllegalArgumentException | DateTimeException ex) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Stored forecast evidence is inconsistent", ex);
        }
        var coverage = traces.entrySet().stream().map(e -> new Coverage(e.getKey(), e.getValue().size(),
            e.getValue().isEmpty() ? null : CLOCK.format(e.getValue().firstKey()),
            e.getValue().isEmpty() ? null : CLOCK.format(e.getValue().lastKey()))).toList();
        var points = List.copyOf(traces.get(chosen).subMap(start.atStartOfDay(), true, end.atStartOfDay(), false).values());
        int hours = (int) ChronoUnit.HOURS.between(start.atStartOfDay(), end.atStartOfDay());
        return new Slice(chosen, "kW", start.toString(), end.toString(),
            "Timezone-naive listed clock labels; no timezone conversion", full ? "prediction-export" : "summary-preview",
            coverage, hours, hours - points.size(), points);
    }

    private static LocalDateTime clock(String timestamp) { return LocalDateTime.parse(timestamp, CLOCK); }
    private static void add(Map<String, TreeMap<LocalDateTime, Point>> traces, String model, String timestamp, double actual, double predicted) {
        LocalDateTime time = clock(timestamp);
        var trace = traces.get(model);
        double residual = actual - predicted;
        if (trace == null || time.isBefore(MARCH.atStartOfDay()) || !time.isBefore(APRIL.atStartOfDay())
                || time.getMinute() != 0 || time.getSecond() != 0 || !Double.isFinite(actual)
                || !Double.isFinite(predicted) || !Double.isFinite(residual)
                || trace.putIfAbsent(time, new Point(timestamp, actual, predicted, residual, Math.abs(residual))) != null) {
            throw new IllegalArgumentException("Invalid or duplicate forecast row");
        }
    }
    private static double number(JsonNode point, String key) {
        if (!point.path(key).isNumber()) throw new IllegalArgumentException("Missing forecast value");
        return point.path(key).asDouble();
    }
    private static boolean close(double a, double b) { return Math.abs(a - b) <= 1e-8 * Math.max(1, Math.max(Math.abs(a), Math.abs(b))); }
}
