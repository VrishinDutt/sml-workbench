package study;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;

final class Comparison {
    record Metrics(double mae, double rmse, double r2) {}
    record Model(String name, Metrics february, Metrics march, int marchSamples) {}
    record Evidence(String februarySelection, String marchLeader,
                    double selectionGapKw, double selectionGainVsPersistenceKw,
                    List<Model> models) {}

    static Evidence from(JsonNode summary) {
        if (summary.path("schemaVersion").asInt() != 1 || !summary.path("march").isArray()) {
            throw new IllegalArgumentException("Unsupported experiment summary");
        }
        var models = new ArrayList<Model>();
        var names = new HashSet<String>();
        int samples = -1;
        for (JsonNode march : summary.path("march")) {
            String name = march.path("model").asText();
            int n = march.path("n").asInt();
            if (name.isBlank() || !names.add(name) || n < 1 || (samples != -1 && samples != n)) {
                throw new IllegalArgumentException("Models do not share a scoring population size");
            }
            samples = n;
            models.add(new Model(name, metrics(summary.path("selection").path(name)), metrics(march), n));
        }
        String selected = summary.path("selected").asText();
        Model selection = model(models, selected);
        Model baseline = model(models, "Persistence");
        Comparator<Model> byMarch = Comparator.comparingDouble((Model m) -> m.march().mae())
            .thenComparing(Model::name);
        Model leader = models.stream().min(byMarch).orElseThrow();
        if (models.stream().anyMatch(m -> m.february().mae() < selection.february().mae())) {
            throw new IllegalArgumentException("Selection disagrees with February MAE");
        }
        models.sort(Comparator.comparingDouble((Model m) -> m.february().mae()).thenComparing(Model::name));
        return new Evidence(selected, leader.name(), selection.march().mae() - leader.march().mae(),
            baseline.march().mae() - selection.march().mae(), List.copyOf(models));
    }

    private static Model model(List<Model> models, String name) {
        return models.stream().filter(m -> m.name().equals(name)).findFirst()
            .orElseThrow(() -> new IllegalArgumentException("Missing model: " + name));
    }

    private static Metrics metrics(JsonNode node) {
        return new Metrics(number(node, "mae"), number(node, "rmse"), number(node, "r2"));
    }

    private static double number(JsonNode node, String key) {
        JsonNode value = node.path(key);
        if (!value.isNumber() || !Double.isFinite(value.asDouble())) {
            throw new IllegalArgumentException("Invalid metric: " + key);
        }
        return value.asDouble();
    }
}
