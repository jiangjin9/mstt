package com.huawei;

import org.eclipse.elk.alg.layered.options.*;
import org.eclipse.elk.core.IGraphLayoutEngine;
import org.eclipse.elk.core.RecursiveGraphLayoutEngine;
import org.eclipse.elk.core.math.ElkPadding;
import org.eclipse.elk.core.options.*;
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

        configure(graph);

        // 执行布局
        layoutEngine.layout(graph, new NullElkProgressMonitor());

        // 输出
        var exportedGraphJson = ElkGraphJson.forGraph(graph)
                .omitUnknownLayoutOptions(true)
                .prettyPrint(true)
                .toJson();
        System.out.print(exportedGraphJson);
    }

    private static void configure(ElkNode graph) {
        int nodeCount = graph.getChildren().size();
        int edgeCount = graph.getChildren().stream()
                .mapToInt(node -> node.getOutgoingEdges().size()) // 对于有向图，统计出边
                .sum();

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

        // 公共参数
        graph.setProperty(LayeredOptions.SPACING_NODE_NODE_BETWEEN_LAYERS, 40.0);
        graph.setProperty(LayeredOptions.SPACING_NODE_NODE, 20.0);

        // 有向图：使用平均出度（更准确）
        double avgOutDegree = nodeCount > 0 ? (double) edgeCount / nodeCount : 0.0;

        boolean hasWideLayerRisk = detectWideLayerRiskDirected(nodeCount, edgeCount, avgOutDegree);

        if (nodeCount <= 3000 && !hasWideLayerRisk) {
            // 小图 + 无风险：高质量
            graph.setProperty(LayeredOptions.NODE_PLACEMENT_STRATEGY, NodePlacementStrategy.LINEAR_SEGMENTS);
            graph.setProperty(LayeredOptions.CROSSING_MINIMIZATION_STRATEGY, CrossingMinimizationStrategy.LAYER_SWEEP);
            graph.setProperty(LayeredOptions.THOROUGHNESS, 2);
            graph.setProperty(LayeredOptions.LAYERING_STRATEGY, LayeringStrategy.NETWORK_SIMPLEX);
            // 有向图建议启用反馈边处理（默认通常已开）
            graph.setProperty(LayeredOptions.FEEDBACK_EDGES, true);

        } else if (nodeCount <= 10000) {
            // 中图：保守使用 BRANDES_KOEPF
            graph.setProperty(LayeredOptions.NODE_PLACEMENT_STRATEGY, NodePlacementStrategy.BRANDES_KOEPF);
            graph.setProperty(LayeredOptions.CROSSING_MINIMIZATION_STRATEGY, CrossingMinimizationStrategy.LAYER_SWEEP);
            graph.setProperty(LayeredOptions.THOROUGHNESS, 1);
            graph.setProperty(LayeredOptions.LAYERING_STRATEGY, LayeringStrategy.LONGEST_PATH);
            graph.setProperty(LayeredOptions.FEEDBACK_EDGES, true);

        } else if (nodeCount <= 20000) {
            // 大图：进一步降级
            graph.setProperty(LayeredOptions.NODE_PLACEMENT_STRATEGY, NodePlacementStrategy.BRANDES_KOEPF);
            graph.setProperty(LayeredOptions.CROSSING_MINIMIZATION_STRATEGY, CrossingMinimizationStrategy.INTERACTIVE);
            graph.setProperty(LayeredOptions.THOROUGHNESS, 0);
            graph.setProperty(LayeredOptions.LAYERING_STRATEGY, LayeringStrategy.LONGEST_PATH);
            graph.setProperty(LayeredOptions.FEEDBACK_EDGES, true);

        } else {
            // 超大图：极速 + 简化
            // 核心极速配置
            graph.setProperty(LayeredOptions.NODE_PLACEMENT_STRATEGY, NodePlacementStrategy.SIMPLE);
            graph.setProperty(LayeredOptions.CROSSING_MINIMIZATION_STRATEGY, CrossingMinimizationStrategy.NONE);
            graph.setProperty(LayeredOptions.THOROUGHNESS, 0);
            graph.setProperty(LayeredOptions.LAYERING_STRATEGY, LayeringStrategy.COFFMAN_GRAHAM); // 更省内存
            graph.setProperty(LayeredOptions.FEEDBACK_EDGES, false);

            // 关键：禁用所有非必要计算
            graph.setProperty(CoreOptions.PORT_CONSTRAINTS, PortConstraints.FIXED_POS);
            graph.setProperty(LayeredOptions.PADDING, new ElkPadding(0.0));

            // 间距缩小
            graph.setProperty(LayeredOptions.SPACING_NODE_NODE_BETWEEN_LAYERS, 20.0);
            graph.setProperty(LayeredOptions.SPACING_NODE_NODE, 8.0);
        }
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

    /**
     * 启发式检测“宽层风险”：
     * 如果图非常稀疏（avgOutDegree < 2）且节点数 > 2000，
     * 很可能包含星型、扇出等结构，导致某一层极宽。
     *
     * @param nodeCount  节点数
     * @param edgeCount  边数
     * @param avgOutDegree  平均出度数
     * @return 是否存在宽层风险
     */
    private static boolean detectWideLayerRiskDirected(int nodeCount, int edgeCount, double avgOutDegree) {
        // 阈值可根据实际数据调整
        final int WIDE_LAYER_MIN_NODES = 2000;
        final double HIGH_FANOUT_THRESHOLD = 2.0;   // 平均出度 < 2 → 可能有少数节点高扇出
        final double SPARSE_EDGE_RATIO = 1.5;       // e < 1.5 * v → 极稀疏

        if (nodeCount < WIDE_LAYER_MIN_NODES) {
            return false;
        }

        // 条件1：整体稀疏（平均出度低）→ 暗示存在高扇出节点
        if (avgOutDegree < HIGH_FANOUT_THRESHOLD) {
            return true;
        }

        // 条件2：边数极少（典型星型或森林）
        return edgeCount < SPARSE_EDGE_RATIO * nodeCount;
    }
}