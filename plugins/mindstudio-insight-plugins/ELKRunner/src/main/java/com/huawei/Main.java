package com.huawei;

import org.eclipse.elk.alg.layered.options.LayeredOptions;
import org.eclipse.elk.core.IGraphLayoutEngine;
import org.eclipse.elk.core.RecursiveGraphLayoutEngine;
import org.eclipse.elk.core.options.CoreOptions;
import org.eclipse.elk.alg.layered.options.NodePlacementStrategy;
import org.eclipse.elk.core.options.Direction;
import org.eclipse.elk.core.options.HierarchyHandling;
import org.eclipse.elk.core.util.NullElkProgressMonitor;
import org.eclipse.elk.graph.json.ElkGraphJson;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

public class Main {
    private static final IGraphLayoutEngine layoutEngine = new RecursiveGraphLayoutEngine();

    public static void main(String[] args) throws IOException {
        if (args.length < 1) {
            System.err.println("Usage: java -jar elk.jar <input-file.json>");
            System.exit(1);
        }

        Path inputFile = Path.of(args[0]);
        if (!Files.exists(inputFile)) {
            System.err.println("Input file does not exist: " + inputFile);
            System.exit(1);
        }

        // 读取文件内容
        String input = Files.readString(inputFile);

        // 解析 JSON
        var graph = ElkGraphJson.forGraph(input).toElk();

        // 指定使用 layered 算法
        // 指定使用 layered 算法（字符串 id）
        graph.setProperty(CoreOptions.ALGORITHM, "org.eclipse.elk.layered");

        int nodeCount = graph.getChildren().size();
        graph.setProperty(LayeredOptions.NODE_PLACEMENT_STRATEGY, nodeCount > 10000 ? NodePlacementStrategy.BRANDES_KOEPF :NodePlacementStrategy.LINEAR_SEGMENTS);

        graph.setProperty(LayeredOptions.SPACING_NODE_NODE_BETWEEN_LAYERS, 40.0);

        graph.setProperty(CoreOptions.HIERARCHY_HANDLING, HierarchyHandling.INCLUDE_CHILDREN);

        graph.setProperty(CoreOptions.DIRECTION, Direction.DOWN);

        // 执行布局
        layoutEngine.layout(graph, new NullElkProgressMonitor());

        // 导出布局后的 JSON
        var exportedGraphJson = ElkGraphJson.forGraph(graph)
                .omitUnknownLayoutOptions(true)
                .prettyPrint(true)
                .toJson();

        System.out.print(exportedGraphJson);
    }
}