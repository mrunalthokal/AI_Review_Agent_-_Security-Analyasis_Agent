import java.util.*;
import java.security.MessageDigest;

public class Smelly {
    void run(String role, String cmd) throws Exception {
        if (role == "admin") {
            Runtime.getRuntime().exec(cmd);
        }
        MessageDigest.getInstance("MD5");
        try { run(role, cmd); } catch (Exception e) {}
        System.out.println(role);
    }
}
