import java.io.File;
import java.util.ArrayList;
import java.util.List;

import javax.xml.parsers.DocumentBuilder;
import javax.xml.parsers.DocumentBuilderFactory;

import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.NodeList;

import groovy.lang.GroovyShell;

/**
 * Parses every JSR223 script embedded in a .jmx with the same Groovy version
 * that ships with JMeter 5.6.3 (3.0.20). Parsing catches syntax errors without
 * executing anything.
 */
public class GroovyParse {

    public static void main(String[] args) throws Exception {
        DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
        f.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        DocumentBuilder b = f.newDocumentBuilder();
        Document doc = b.parse(new File(args[0]));

        NodeList props = doc.getElementsByTagName("stringProp");
        GroovyShell shell = new GroovyShell();
        int ok = 0;
        int fail = 0;
        List<String> names = new ArrayList<>();

        for (int i = 0; i < props.getLength(); i++) {
            Element p = (Element) props.item(i);
            if (!"script".equals(p.getAttribute("name"))) {
                continue;
            }
            String script = p.getTextContent();
            String owner = "?";
            org.w3c.dom.Node n = p.getParentNode();
            while (n != null) {
                if (n instanceof Element) {
                    Element e = (Element) n;
                    if (e.hasAttribute("testname")) {
                        owner = e.getAttribute("testname");
                        break;
                    }
                }
                n = n.getParentNode();
            }
            names.add(owner);
            try {
                shell.parse(script, owner.replaceAll("[^A-Za-z0-9]+", "_") + ".groovy");
                System.out.println("GROOVY_OK   " + owner + "  (" + script.length() + " chars)");
                ok++;
            } catch (Throwable t) {
                System.out.println("GROOVY_FAIL " + owner + " -> " + t.getClass().getSimpleName() + ": " + t.getMessage());
                fail++;
            }
        }

        System.out.println("SCRIPTS=" + (ok + fail) + " OK=" + ok + " FAIL=" + fail);
        if (fail > 0) {
            System.exit(2);
        }
    }
}
