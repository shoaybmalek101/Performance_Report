import java.io.File;

import org.apache.jmeter.config.CSVDataSet;
import org.apache.jmeter.control.TransactionController;
import org.apache.jmeter.engine.PreCompiler;
import org.apache.jmeter.engine.TurnElementsOn;
import org.apache.jmeter.protocol.http.sampler.HTTPSamplerProxy;
import org.apache.jmeter.save.SaveService;
import org.apache.jmeter.testbeans.TestBean;
import org.apache.jmeter.testbeans.TestBeanHelper;
import org.apache.jmeter.testelement.TestElement;
import org.apache.jmeter.threads.ThreadGroup;
import org.apache.jmeter.util.JMeterUtils;
import org.apache.jorphan.collections.HashTree;

/**
 * Loads a .jmx with JMeter's own SaveService and evaluates it exactly the way
 * StandardJMeterEngine does before starting threads:
 *
 *   SaveService.loadTree -> PreCompiler (function replacement) -> TurnElementsOn
 *
 * Then it reads the Thread Group settings. "late" properties are applied AFTER
 * the function replacement, which is what happens at runtime when the setup
 * thread group writes a JMeter property that the main thread group consumes.
 *
 * No sampler is executed and no network request is made.
 *
 * Usage: ValidateJmx <jmeterHome> <plan.jmx> [lateProps k=v,k=v]
 */
public class ValidateJmx {

    private static int elements = 0;
    private static int samplers = 0;
    private static int transactions = 0;
    private static int csv = 0;
    private static int multipart = 0;

    public static void main(String[] args) throws Exception {
        String home = args[0];
        String jmx = args[1];

        JMeterUtils.setJMeterHome(home);
        JMeterUtils.loadJMeterProperties(home + File.separator + "bin" + File.separator + "jmeter.properties");
        JMeterUtils.initLocale();
        SaveService.loadProperties();

        HashTree tree = SaveService.loadTree(new File(jmx));

        // This is the first thing StandardJMeterEngine.run() does.
        tree.traverse(new PreCompiler());
        tree.traverse(new TurnElementsOn());

        // Simulate the setup thread group writing properties after compile time.
        if (args.length > 2 && !args[2].isEmpty()) {
            for (String pair : args[2].split(",")) {
                String[] kv = pair.split("=", 2);
                JMeterUtils.getJMeterProperties().setProperty(kv[0], kv[1]);
                System.out.println("LATE_PROP " + kv[0] + "=" + kv[1]);
            }
        }

        walk(tree, 0);

        System.out.println("ELEMENTS=" + elements);
        System.out.println("SAMPLERS=" + samplers);
        System.out.println("TRANSACTIONS=" + transactions);
        System.out.println("CSV_DATASETS=" + csv);
        System.out.println("MULTIPART_SAMPLERS=" + multipart);
        System.out.println("PARSE_AND_COMPILE_OK");
    }

    private static void walk(HashTree tree, int depth) {
        for (Object key : tree.keySet()) {
            if (key instanceof TestElement) {
                TestElement el = (TestElement) key;
                elements++;

                // TestCompiler does this for every element before a thread runs.
                if (el instanceof TestBean) {
                    TestBeanHelper.prepare(el);
                }

                if (el instanceof HTTPSamplerProxy) {
                    samplers++;
                    HTTPSamplerProxy s = (HTTPSamplerProxy) el;
                    if (s.getPropertyAsBoolean("HTTPSampler.DO_MULTIPART_POST")) {
                        multipart++;
                    }
                } else if (el instanceof TransactionController) {
                    transactions++;
                    System.out.println("TX " + el.getName());
                } else if (el instanceof CSVDataSet) {
                    csv++;
                    CSVDataSet c = (CSVDataSet) el;
                    System.out.println("CSV file=" + c.getFilename()
                            + " vars=" + c.getVariableNames()
                            + " share=" + c.getShareMode());
                } else if (el instanceof ThreadGroup) {
                    ThreadGroup tg = (ThreadGroup) el;
                    System.out.println("TG name=" + tg.getName()
                            + " threads=" + tg.getNumThreads()
                            + " rampup=" + tg.getRampUp()
                            + " scheduler=" + tg.getScheduler()
                            + " duration=" + tg.getDuration());
                }
            }
            walk(tree.get(key), depth + 1);
        }
    }
}
