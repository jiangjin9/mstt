/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use smartstring::alias::String;
use ahash::{HashMap, HashMapExt};
use crate::commands::Point;
use crate::commands::utils::elk::RenderNode;

// 多边形：点的有序列表（逆时针）
pub type Polygon = Vec<Point>;

// 计算每个子图的凸包外边框（带 2px 间隙）
pub fn compute_subgraph_polygons(
    subgraph: &RenderNode,
) -> Polygon {
    let padding = 0.0;

    let mut points = Vec::new();

    // 步骤1: 收集每个节点扩展后的四个角点
    let left = subgraph.x as f32 - padding;
    let right = subgraph.x as f32 + subgraph.width as f32 + padding;
    let top = subgraph.y as f32 - padding;
    let bottom = subgraph.y as f32 + subgraph.height as f32 + padding;

    points.push(Point { x: left, y: top });
    points.push(Point { x: right, y: top });
    points.push(Point { x: right, y: bottom });
    points.push(Point { x: left, y: bottom });

    // 步骤2: 计算凸包
    convex_hull(&points).unwrap_or_else(|| points)
}

// Andrew's Monotone Chain Algorithm for Convex Hull
fn convex_hull(points: &[Point]) -> Option<Polygon> {
    if points.is_empty() {
        return None;
    }

    let mut points: Vec<_> = points.iter().collect();
    points.sort_by(|a, b| {
        a.x.partial_cmp(&b.x)
            .unwrap()
            .then_with(|| a.y.partial_cmp(&b.y).unwrap())
    });

    // 去重（可选）
    points.dedup_by(|a, b| (a.x - b.x).abs() < 1e-5 && (a.y - b.y).abs() < 1e-5);

    if points.len() == 1 {
        return Some(vec![*points[0]]);
    }

    // 构建上下凸包
    let mut lower = Vec::new();
    let mut upper = Vec::new();

    for &p in points.iter() {
        while lower.len() >= 2 {
            let q = lower[lower.len() - 1];
            let r = lower[lower.len() - 2];
            if cross(r, q, p) <= 0.0 {
                lower.pop();
            } else {
                break;
            }
        }
        lower.push(p.clone());
    }

    for points_iter in points.iter().rev() {
        let &p = points_iter;
        while upper.len() >= 2 {
            let q = upper[upper.len() - 1];
            let r = upper[upper.len() - 2];
            if cross(r, q, p) <= 0.0 {
                upper.pop();
            } else {
                break;
            }
        }
        upper.push(p.clone());
    }

    // 合并：lower 包含首尾，upper 也包含首尾 → 去掉重复的首尾
    let mut hull = Vec::new();
    hull.extend_from_slice(&lower[..lower.len() - 1]);
    hull.extend_from_slice(&upper[..upper.len() - 1]);

    // 如果只剩一个点
    if hull.is_empty() {
        if let Some(&p) = points.first() {
            hull.push(p.clone());
        }
    }

    Some(hull)
}

// 向量叉积：(q - r) × (p - r)
fn cross(r: Point, q: Point, p: &Point) -> f32 {
    (q.x - r.x) * (p.y - r.y) - (q.y - r.y) * (p.x - r.x)
}