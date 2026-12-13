import dste.DSTE;
import dste.datasupport.file.IntegratedTrajectoryFile;
import dste.datasupport.trajectories.Trajectory;
import com.sun.javafx.application.PlatformImpl;
import javafx.stage.Stage;

import java.io.File;
import java.lang.reflect.Method;

/** Starts the DSTE viewer and loads an integrated trajectory with DSTE's own parser. */
public final class DsteTrajectoryLauncher {
    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("Usage: DsteTrajectoryLauncher <integrated-trajectory-file>");
            System.exit(2);
        }
        File trajectory = new File(args[0]).getCanonicalFile();
        if (!trajectory.isFile()) {
            throw new IllegalArgumentException("Trajectory file does not exist: " + trajectory);
        }
        PlatformImpl.startup(() -> {
            try {
                Stage stage = new Stage();
                DSTE dste = new DSTE();
                dste.init();
                dste.start(stage);
                stage.setWidth(1100);
                stage.setHeight(760);
                stage.centerOnScreen();
                stage.show();
                PlatformImpl.runLater(() -> {
                    try {
                        IntegratedTrajectoryFile integratedFile = new IntegratedTrajectoryFile(trajectory.getPath());
                        integratedFile.parseContent();
                        Trajectory parsedTrajectory = integratedFile.getTrajectory();
                        Method renderTrajectory = DSTE.class.getDeclaredMethod("render3DTrajectory", Trajectory.class);
                        renderTrajectory.setAccessible(true);
                        renderTrajectory.invoke(dste, parsedTrajectory);
                    } catch (Throwable error) {
                        error.printStackTrace();
                        PlatformImpl.exit();
                        System.exit(1);
                    }
                });
            } catch (Throwable error) {
                error.printStackTrace();
                PlatformImpl.exit();
                System.exit(1);
            }
        });
    }
}
