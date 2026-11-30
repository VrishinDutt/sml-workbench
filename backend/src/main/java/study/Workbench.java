package study;

import java.nio.file.*;
import java.time.LocalDate;
import java.util.*;
import java.util.concurrent.TimeUnit;
import com.fasterxml.jackson.databind.*;
import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@SpringBootApplication
@RestController
@RequestMapping("/api")
public class Workbench {
    private static final String DIGEST = "800eb39ee080dcb43d30f33eabc517fa1962334bb1564a5c9d3f68f18bad4cde";
    private final JdbcTemplate db;
    private final ObjectMapper json;
    private final Path root = Path.of(System.getenv().getOrDefault("AAT_ROOT", ".")).toAbsolutePath().normalize();
    public Workbench(JdbcTemplate db, ObjectMapper json) {
        this.db = db;
        this.json = json;
    }
    public static void main(String[] args) { SpringApplication.run(Workbench.class, args); }

    @GetMapping("/dataset")
    public Map<String,Object> dataset() {
        return Map.of("name","Norwegian dairy • electric boiler","sha256", DIGEST,
            "source","10.5281/zenodo.22877098","start","2024-01-01","endExclusive","2024-04-01",
            "units","kW","scope","One-step prediction on hourly meter labels");
    }

    public record Review(String source, JsonNode result, Comparison.Evidence comparison) {}

    @GetMapping("/reference")
    public Review reference() throws java.io.IOException {
        JsonNode result = json.readTree(root.resolve("evidence/summary.json").toFile());
        return review("submission-reference", result);
    }

    @GetMapping("/runs/{id}/review")
    public Review runReview(@PathVariable UUID id) {
        var row = get(id);
        if (!"COMPLETED".equals(row.get("state"))) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "The run is not complete");
        }
        return review("completed-run", (JsonNode) row.get("result"));
    }

    private Review review(String source, JsonNode result) {
        if (!DIGEST.equals(result.path("datasetSha256").asText())) {
            throw new IllegalArgumentException("Unexpected comparison dataset");
        }
        return new Review(source, result, Comparison.from(result));
    }

    @GetMapping("/reference/forecast")
    public Forecast.Slice referenceForecast(@RequestParam(required=false) String model,
            @RequestParam LocalDate start, @RequestParam LocalDate endExclusive) throws java.io.IOException {
        var reference = reference();
        return Forecast.from(root.resolve("evidence"), reference.result(), model, start, endExclusive);
    }

    @GetMapping("/runs/{id}/forecast")
    public Forecast.Slice runForecast(@PathVariable UUID id, @RequestParam(required=false) String model,
            @RequestParam LocalDate start, @RequestParam LocalDate endExclusive) throws java.io.IOException {
        var review = runReview(id);
        return Forecast.from(root.resolve("runs").resolve(id.toString()), review.result(), model, start, endExclusive);
    }

    public record Request(UUID id, String mode, LocalDate start, LocalDate endExclusive) {}

    @PostMapping("/runs")
    public ResponseEntity<?> run(@RequestBody Request req) throws Exception {
        if(req.id()==null || req.mode()==null || !Set.of("history","compare").contains(req.mode())
            || !LocalDate.of(2024,1,1).equals(req.start()) || !LocalDate.of(2024,4,1).equals(req.endExclusive()))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Choose an admitted development configuration");
        int inserted = db.update("insert into aat_run(id,mode,state) values (?,?,'RUNNING') on conflict do nothing",req.id(),req.mode());
        if(inserted == 0) {
            if (!req.mode().equals(db.queryForObject("select mode from aat_run where id=?",String.class,req.id())))
                throw new ResponseStatusException(HttpStatus.CONFLICT,"Run ID belongs to a different configuration");
            return ResponseEntity.ok(get(req.id()));
        }
        Process worker = null;
        try {
            Path out = Files.createDirectories(root.resolve("runs").resolve(req.id().toString()));
            worker = new ProcessBuilder(System.getenv().getOrDefault("AAT_PYTHON","python3"),
                root.resolve("engine/study.py").toString(),"--mode",req.mode(),"--out",out.toString())
                .redirectErrorStream(true).redirectOutput(out.resolve("worker.log").toFile()).start();
            if(!worker.waitFor(120,TimeUnit.SECONDS) || worker.exitValue()!=0)
                throw new IllegalStateException("Worker failed or exceeded two minutes");
            JsonNode result = json.readTree(out.resolve("summary.json").toFile());
            if(!DIGEST.equals(result.path("datasetSha256").asText()) || !req.mode().equals(result.path("mode").asText())
                || result.path("schemaVersion").asInt()!=1 || result.path("march").isEmpty())
                throw new IllegalStateException("Incomplete worker result");
            Comparison.from(result);
            db.update("update aat_run set state='COMPLETED',result=cast(? as jsonb) where id=?",result.toString(),req.id());
        } catch(Exception ex) {
            if(worker!=null && worker.isAlive()) worker.destroyForcibly();
            db.update("update aat_run set state='FAILED',reason=? where id=?","Worker failed. Inspect local run log.",req.id());
            if(ex instanceof InterruptedException) Thread.currentThread().interrupt();
            return ResponseEntity.internalServerError().body(get(req.id()));
        }
        return ResponseEntity.status(201).body(get(req.id()));
    }

    @GetMapping("/runs")
    public List<Map<String,Object>> history() {
        return db.queryForList("select id,mode,state,created_at from aat_run order by created_at desc limit 50");
    }

    @GetMapping("/runs/{id}")
    public Map<String,Object> get(@PathVariable UUID id) {
        var rows = db.query("select mode,state,created_at,result::text,reason from aat_run where id=?",(rs,i)->{
            Map<String,Object> row = new LinkedHashMap<>();
            row.put("id",id); row.put("mode",rs.getString(1)); row.put("state",rs.getString(2));
            row.put("created_at",rs.getTimestamp(3).toInstant().toString());
            if(rs.getString(4)!=null) {
                try { row.put("result",json.readTree(rs.getString(4))); }
                catch(Exception ex) { throw new IllegalStateException(ex); }
            }
            row.put("reason",rs.getString(5)); return row;
        },id);
        if(rows.isEmpty()) throw new ResponseStatusException(HttpStatus.NOT_FOUND,"Unknown run");
        return rows.get(0);
    }

    // Single local application instance owns the worker lifecycle.
    @org.springframework.context.event.EventListener(org.springframework.boot.context.event.ApplicationReadyEvent.class)
    public void recoverInterruptedRuns() {
        db.update("update aat_run set state='FAILED',reason='Application restarted during execution' where state='RUNNING'");
    }
}
