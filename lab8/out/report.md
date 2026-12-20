# Lab 8 - Global convexity

Authors - Piotr Foltyniewicz 160295, Jakub Adamski 160291

## Problem description

Select 100 distinct nodes from 200 and arrange them in a closed cycle. Minimize selected-node costs plus rounded Euclidean edge lengths, including the closing edge.

For each instance, use greedy local search from lab 3 to generate 1000 local optima from random cycles.

## Pseudocode

The features are selected nodes or undirected edges, including the closing edge. Subtracting one from each feature count excludes the current run from the average. Matching edge sets identify the reference cycle even after rotation or reversal. Each chart gives the Pearson correlation coefficient r between objective value and overlap.

```text
for each instance:
    for run = 1 to 1000:
        S = cycle from the first 100 nodes of a random permutation
        repeat:
            moves = all selected-node replacements and 2-opt moves of S
            move = first move in random order with objective delta < 0
            if no such move exists: break
            S = apply move to S
        save S and its objective F(S)
    best = first optimum with the lowest objective
    ils = best ILS cycle from lab 6
    for each feature type in [edges, selected nodes]:
        start an empty point list for the average, best and ils
        count[f] = number of sampled cycles containing feature f
        for each sampled cycle S:
            average = sum(count[f] - 1 for f in FEATURES(S)) / 999
            add (F(S), average) to the points for the average
            for each reference in [best, ils]:
                if EDGE_SET(S) differs from EDGE_SET(reference):
                    overlap = size of (FEATURES(S) intersect FEATURES(reference))
                    add (F(S), overlap) to the points for that reference
        for each of the three sets of points (x, y):
            dx = x - mean(x), dy = y - mean(y)
            r = sum(dx * dy) / sqrt(sum(dx^2) * sum(dy^2))
            plot the points (x, y) and report Pearson r
```

## Results

### Objective function values

| Reference | TSPA | TSPB |
| --- | --- | --- |
| Best of 1000 local optima | 73329 | 49988 |
| ILS (lab 6) | 71514 | 48152 |

### Pearson correlation coefficients

| Comparison | Measure | TSPA (r) | TSPB (r) |
| --- | --- | --- | --- |
| Average over other optima | Common edges | -0.622 | -0.637 |
| Average over other optima | Common selected nodes | -0.423 | -0.458 |
| Best of 1000 local optima | Common edges | -0.556 | -0.486 |
| Best of 1000 local optima | Common selected nodes | -0.625 | -0.527 |
| ILS (lab 6) | Common edges | -0.608 | -0.604 |
| ILS (lab 6) | Common selected nodes | -0.687 | -0.673 |

## Visualizations

### TSPA

#### Average over other optima

![TSPA - Average over other optima - Common edges](generated/TSPA_average_edges.png)

![TSPA - Average over other optima - Common selected nodes](generated/TSPA_average_nodes.png)

#### Best of 1000 local optima

![TSPA - Best of 1000 local optima - Common edges](generated/TSPA_best_local_edges.png)

![TSPA - Best of 1000 local optima - Common selected nodes](generated/TSPA_best_local_nodes.png)

#### ILS (lab 6)

![TSPA - ILS (lab 6) - Common edges](generated/TSPA_best_method_edges.png)

![TSPA - ILS (lab 6) - Common selected nodes](generated/TSPA_best_method_nodes.png)

### TSPB

#### Average over other optima

![TSPB - Average over other optima - Common edges](generated/TSPB_average_edges.png)

![TSPB - Average over other optima - Common selected nodes](generated/TSPB_average_nodes.png)

#### Best of 1000 local optima

![TSPB - Best of 1000 local optima - Common edges](generated/TSPB_best_local_edges.png)

![TSPB - Best of 1000 local optima - Common selected nodes](generated/TSPB_best_local_nodes.png)

#### ILS (lab 6)

![TSPB - ILS (lab 6) - Common edges](generated/TSPB_best_method_edges.png)

![TSPB - ILS (lab 6) - Common selected nodes](generated/TSPB_best_method_nodes.png)

## Conclusions

When overlap is averaged over the other optima, common edges are more strongly associated with a low objective value than common nodes on both instances. Better optima tend to use the connections that recur across the sample.

With either single reference, common nodes have the stronger correlation on both instances. Better optima tend to share more of the reference's selected nodes even when they connect them differently. The ILS cycle gives a stronger correlation for both measures than the best of the 1000 optima, so the choice of reference matters for this comparison.

The negative correlations on both instances support global convexity in the sampled optima. The spread in the plots shows that solutions with similar overlap can still differ substantially in cost. Overlap indicates promising parts of the search space, with the objective needed to rank individual cycles.

## Source code

- [Experiment runner](../src/lab8_experiment.cpp)
- [Greedy local search](../../lab3/src/local_search_methods.cpp)
- [ILS reference cycles](../../lab6/out/generated/best_solutions.csv)
- [Pearson correlation and report generator](../src/create_report.py)
