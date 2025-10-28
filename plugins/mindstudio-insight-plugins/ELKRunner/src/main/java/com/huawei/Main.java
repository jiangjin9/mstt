/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
package com.huawei;

import org.eclipse.elk.alg.layered.options.CrossingMinimizationStrategy;
import org.eclipse.elk.alg.layered.options.LayeredOptions;
import org.eclipse.elk.core.IGraphLayoutEngine;
import org.eclipse.elk.core.RecursiveGraphLayoutEngine;
import org.eclipse.elk.core.options.CoreOptions;
import org.eclipse.elk.alg.layered.options.NodePlacementStrategy;
import org.eclipse.elk.core.options.Direction;
import org.eclipse.elk.core.options.HierarchyHandling;
import org.eclipse.elk.core.util.NullElkProgressMonitor;
import org.eclipse.elk.graph.ElkNode;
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

        String input = Files.readString(inputFile);
        var graph = ElkGraphJson.forGraph(input).toElk();

        int nodeCount = graph.getChildren().size();

        // 🔍 智能检测：是否存在至少一个节点包含子节点（即嵌套结构）？
        boolean hasHierarchy = hasNestedChildren(graph);

        if (hasHierarchy) {
            // 仅当有嵌套时才启用递归布局
            graph.setProperty(CoreOptions.HIERARCHY_HANDLING, HierarchyHandling.INCLUDE_CHILDREN);
        }
        // 否则：不设置 HIERARCHY_HANDLING，ELK 默认只布局顶层（最快）

        // 布局算法配置
        graph.setProperty(CoreOptions.ALGORITHM, "org.eclipse.elk.layered");
        graph.setProperty(CoreOptions.DIRECTION, Direction.DOWN);

        // 根据规模优化策略
        if (nodeCount > 5000) {
            // 性能模式
            graph.setProperty(LayeredOptions.NODE_PLACEMENT_STRATEGY, NodePlacementStrategy.BRANDES_KOEPF);
            graph.setProperty(LayeredOptions.CROSSING_MINIMIZATION_STRATEGY, CrossingMinimizationStrategy.LAYER_SWEEP);
            graph.setProperty(LayeredOptions.THOROUGHNESS, 1);
        } else {
            // 质量模式（小图）
            graph.setProperty(LayeredOptions.NODE_PLACEMENT_STRATEGY, NodePlacementStrategy.LINEAR_SEGMENTS);
            graph.setProperty(LayeredOptions.CROSSING_MINIMIZATION_STRATEGY, CrossingMinimizationStrategy.LAYER_SWEEP);
            graph.setProperty(LayeredOptions.THOROUGHNESS, 2);
        }

        graph.setProperty(LayeredOptions.SPACING_NODE_NODE_BETWEEN_LAYERS, 40.0);

        // 执行布局
        layoutEngine.layout(graph, new NullElkProgressMonitor());

        // 输出
        var exportedGraphJson = ElkGraphJson.forGraph(graph)
                .omitUnknownLayoutOptions(true)
                .prettyPrint(true)
                .toJson();
        System.out.print(exportedGraphJson);
    }

    /**
     * 递归检查图中是否存在任何节点包含子节点（children）
     */
    private static boolean hasNestedChildren(ElkNode graph) {
        return graph.getChildren().stream()
                .anyMatch(Main::hasChildren);
    }

    private static boolean hasChildren(ElkNode node) {
        // 检查该节点是否有子节点（即是否为复合节点）
        if (node.getChildren() != null && !node.getChildren().isEmpty()) {
            return true;
        }
        // 可选：递归检查子图中的子节点（通常不需要，因为 layoutEngine 会处理）
        // 但为了彻底检测，可以递归（不过对性能影响极小，因只在预处理阶段）
        for (ElkNode child : node.getChildren()) {
            if (hasChildren(child)) {
                return true;
            }
        }
        return false;
    }
}