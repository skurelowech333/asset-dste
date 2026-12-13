import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Extracts DSTE-compatible observed trajectory statistics and JSON tolerances.
 *
 * The integrated-trajectory format stores states and system metadata, but not
 * solver constraints. This extractor mirrors the observable statistics exposed
 * by DSTE's Trajectory/FuncUtils classes without requiring JavaFX or optional
 * DSTE runtime dependencies.
 */
public final class DsteMetadataExtractor {
    private static final Pattern NUMBER = Pattern.compile(
            "\"([A-Za-z][A-Za-z0-9]*)\"\\s*:\\s*([-+0-9.eE]+)");
    private static final Pattern METADATA = Pattern.compile(
            "^\\s*([A-Za-z][A-Za-z0-9]*)\\s*=\\s*(.*?)\\s*$");
    private static final Pattern STATE = Pattern.compile(
            "^\\s*[-+0-9.eE]+(?:[\\s,]+[-+0-9.eE]+){6}\\s*$");

    private DsteMetadataExtractor() {
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1 || args.length > 3) {
            System.err.println(
                    "Usage: DsteMetadataExtractor <trajectory.dste.txt> "
                            + "[configuration.json] [output.json]");
            System.exit(2);
        }
        Path trajectoryPath = Path.of(args[0]).toAbsolutePath().normalize();
        Path configurationPath = args.length >= 2
                ? Path.of(args[1]).toAbsolutePath().normalize() : null;
        Path outputPath = args.length == 3
                ? Path.of(args[2]).toAbsolutePath().normalize() : null;
        ParsedTrajectory trajectory = parseTrajectory(trajectoryPath);
        String json = buildJson(trajectory, configurationPath);
        if (outputPath == null) {
            System.out.println(json);
        } else {
            if (outputPath.getParent() != null) {
                Files.createDirectories(outputPath.getParent());
            }
            Files.writeString(outputPath, json + System.lineSeparator(),
                    StandardCharsets.UTF_8);
            System.out.println("Wrote " + outputPath);
        }
    }

    private static ParsedTrajectory parseTrajectory(Path path) throws IOException {
        Map<String, String> metadata = new LinkedHashMap<>();
        List<double[]> states = new ArrayList<>();
        for (String line : Files.readAllLines(path, StandardCharsets.UTF_8)) {
            Matcher metadataMatch = METADATA.matcher(line);
            if (metadataMatch.matches()) {
                metadata.put(metadataMatch.group(1), metadataMatch.group(2).trim());
            } else if (STATE.matcher(line).matches()) {
                String[] values = line.trim().replace(',', ' ').split("\\s+");
                double[] state = new double[7];
                for (int index = 0; index < state.length; index++) {
                    state[index] = Double.parseDouble(values[index]);
                    if (!Double.isFinite(state[index])) {
                        throw new IllegalArgumentException("Non-finite state in " + path);
                    }
                }
                states.add(state);
            }
        }
        for (String key : new String[]{"GM1", "GM2", "lstar", "rP2", "regime"}) {
            if (!metadata.containsKey(key)) {
                throw new IllegalArgumentException("Missing DSTE metadata: " + key);
            }
        }
        if (states.size() < 2) {
            throw new IllegalArgumentException("DSTE file contains fewer than two states");
        }
        for (int i = 1; i < states.size(); i++) {
            if (!(states.get(i - 1)[0] < states.get(i)[0])) {
                throw new IllegalArgumentException("DSTE time is not strictly increasing");
            }
        }
        return new ParsedTrajectory(path, metadata, states);
    }

    private static String buildJson(ParsedTrajectory trajectory,
                                    Path configurationPath) throws IOException {
        Map<String, String> m = trajectory.metadata;
        double gm1 = number(m, "GM1");
        double gm2 = number(m, "GM2");
        double mu = gm2 / (gm1 + gm2);
        double[] min = {Double.POSITIVE_INFINITY, Double.POSITIVE_INFINITY,
                Double.POSITIVE_INFINITY};
        double[] max = {Double.NEGATIVE_INFINITY, Double.NEGATIVE_INFINITY,
                Double.NEGATIVE_INFINITY};
        double minRadius = Double.POSITIVE_INFINITY;
        double maxRadius = 0.0;
        double minVelocity = Double.POSITIVE_INFINITY;
        double maxVelocity = 0.0;
        double minP1 = Double.POSITIVE_INFINITY;
        double minP2 = Double.POSITIVE_INFINITY;
        double jacobiMin = Double.POSITIVE_INFINITY;
        double jacobiMax = Double.NEGATIVE_INFINITY;

        for (double[] row : trajectory.states) {
            double radius = norm(row[1], row[2], row[3]);
            double velocity = norm(row[4], row[5], row[6]);
            double p1 = norm(row[1] + mu, row[2], row[3]);
            double p2 = norm(row[1] - 1.0 + mu, row[2], row[3]);
            double jacobi = row[1] * row[1] + row[2] * row[2]
                    + 2.0 * ((1.0 - mu) / p1 + mu / p2) - velocity * velocity;
            for (int i = 0; i < 3; i++) {
                min[i] = Math.min(min[i], row[i + 1]);
                max[i] = Math.max(max[i], row[i + 1]);
            }
            minRadius = Math.min(minRadius, radius);
            maxRadius = Math.max(maxRadius, radius);
            minVelocity = Math.min(minVelocity, velocity);
            maxVelocity = Math.max(maxVelocity, velocity);
            minP1 = Math.min(minP1, p1);
            minP2 = Math.min(minP2, p2);
            jacobiMin = Math.min(jacobiMin, jacobi);
            jacobiMax = Math.max(jacobiMax, jacobi);
        }

        StringBuilder json = new StringBuilder("{\n");
        field(json, "source", trajectory.path.toString(), 1, true);
        field(json, "format", "DSTE Integrated Trajectory File", 1, true);
        field(json, "regime", m.get("regime"), 1, true);
        field(json, "metadata_source", "trajectory_header", 1, true);
        field(json, "statistics_semantics",
                "DSTE-compatible observed trajectory statistics", 1, true);
        json.append(indent(1)).append("\"observed_not_solver_bounds\": true,\n");
        numberField(json, "sample_count", trajectory.states.size(), 1, true);
        numberField(json, "time_start_nd", trajectory.states.get(0)[0], 1, true);
        numberField(json, "time_end_nd",
                trajectory.states.get(trajectory.states.size() - 1)[0], 1, true);

        json.append(indent(1)).append("\"system_constants\": {\n");
        numberField(json, "GM1", gm1, 2, true);
        numberField(json, "GM2", gm2, 2, true);
        numberField(json, "lstar", number(m, "lstar"), 2, true);
        numberField(json, "rP2", number(m, "rP2"), 2, true);
        numberField(json, "JC_header", number(m, "JC", Double.NaN), 2, false);
        json.append(indent(1)).append("},\n");

        json.append(indent(1)).append("\"observed_bounds\": {\n");
        numberField(json, "x_nd_min", min[0], 2, true);
        numberField(json, "x_nd_max", max[0], 2, true);
        numberField(json, "y_nd_min", min[1], 2, true);
        numberField(json, "y_nd_max", max[1], 2, true);
        numberField(json, "z_nd_min", min[2], 2, true);
        numberField(json, "z_nd_max", max[2], 2, true);
        numberField(json, "radius_nd_min", minRadius, 2, true);
        numberField(json, "radius_nd_max", maxRadius, 2, true);
        numberField(json, "velocity_nd_min", minVelocity, 2, true);
        numberField(json, "velocity_nd_max", maxVelocity, 2, false);
        json.append(indent(1)).append("},\n");

        json.append(indent(1)).append("\"derived_statistics\": {\n");
        numberField(json, "jacobi_min", jacobiMin, 2, true);
        numberField(json, "jacobi_max", jacobiMax, 2, true);
        numberField(json, "jacobi_span", jacobiMax - jacobiMin, 2, true);
        numberField(json, "p1_close_approach_nd", minP1, 2, true);
        numberField(json, "p2_close_approach_nd", minP2, 2, false);
        json.append(indent(1)).append("},\n");

        json.append(indent(1)).append("\"configuration_tolerances\": ");
        json.append(configurationPath == null ? "null"
                : readConfiguration(configurationPath)).append(",\n");
        json.append(indent(1)).append("\"notes\": [\n");
        json.append(indent(2))
                .append("\"observed_bounds describe the exported trajectory, not DSTE input constraints\",\n");
        json.append(indent(2))
                .append("\"configuration_tolerances are copied from the supplied JSON configuration\"\n");
        json.append(indent(1)).append("]\n}");
        return json.toString();
    }

    private static String readConfiguration(Path path) throws IOException {
        String content = Files.readString(path, StandardCharsets.UTF_8);
        StringBuilder json = new StringBuilder("{\n");
        field(json, "source", path.toString(), 2, true);
        json.append(indent(2)).append("\"values\": {\n");
        Matcher matcher = NUMBER.matcher(content);
        boolean first = true;
        while (matcher.find()) {
            if (!first) {
                json.append(",\n");
            }
            json.append(indent(3)).append("\"").append(escape(matcher.group(1)))
                    .append("\": ").append(matcher.group(2));
            first = false;
        }
        if (!first) {
            json.append("\n");
        }
        json.append(indent(2)).append("}\n").append(indent(1)).append("}");
        return json.toString();
    }

    private static double number(Map<String, String> metadata, String key) {
        return number(metadata, key, Double.NaN);
    }

    private static double number(Map<String, String> metadata, String key,
                                 double fallback) {
        return metadata.containsKey(key)
                ? Double.parseDouble(metadata.get(key)) : fallback;
    }

    private static double norm(double x, double y, double z) {
        return Math.sqrt(x * x + y * y + z * z);
    }

    private static void field(StringBuilder json, String key, String value,
                              int level, boolean comma) {
        json.append(indent(level)).append("\"").append(escape(key))
                .append("\": \"").append(escape(value == null ? "" : value))
                .append("\"");
        if (comma) {
            json.append(",");
        }
        json.append("\n");
    }

    private static void numberField(StringBuilder json, String key, double value,
                                    int level, boolean comma) {
        json.append(indent(level)).append("\"").append(escape(key)).append("\": ")
                .append(formatNumber(value));
        if (comma) {
            json.append(",");
        }
        json.append("\n");
    }

    private static String formatNumber(double value) {
        return Double.isFinite(value)
                ? String.format(Locale.ROOT, "%.16g", value) : "null";
    }

    private static String indent(int level) {
        return "  ".repeat(level);
    }

    private static String escape(String value) {
        return value.replace("\\", "\\\\").replace("\"", "\\\"");
    }

    private record ParsedTrajectory(Path path, Map<String, String> metadata,
                                    List<double[]> states) {
    }
}
