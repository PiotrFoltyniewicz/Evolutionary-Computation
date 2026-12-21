# Lab 8 - Global convexity

Authors - Piotr Foltyniewicz 160295, Jakub Adamski 160291

## Problem description

Select 100 distinct nodes from 200 and arrange them in a closed cycle. Minimize selected-node costs plus rounded Euclidean edge lengths, including the closing edge.

For each instance, use greedy local search from lab 3 to generate 1000 local optima from random cycles.

## Pseudocode

### Finding local optima

A node replacement swaps a selected node for an unselected one. A 2-opt move changes two edges in the cycle and keeps the same selected nodes.

```text
for each instance:
    repeat 1000 times:
        shuffle all 200 nodes and make a cycle from the first 100
        repeat:
            check node replacements and 2-opt moves in random order
            if a move lowers the cost:
                apply the first move that lowers it
            else:
                save the cycle and its cost, then finish this run
```

### Preparing the chart points

Best greedy is the best of the 1000 saved cycles. If several saved cycles tie for best, take the first. ILS is the best cycle from iterated local search in lab 6. Count edges in either direction, including the closing edge. Subtract one from each count for the average to leave out the cycle being plotted.

```text
for each instance, do this once for edges and once for selected nodes:
    count how many saved cycles contain each edge or node
    for each saved cycle:
        sum the counts of its edges or nodes, subtracting one from each
        divide the sum by 999 to get the average count
        plot (cost, average count) on the chart for the average
        for each of [best greedy, ILS]:
            if the two cycles differ in at least one edge:
                count how many edges or nodes they share
                plot (cost, common count) on the chart for that comparison
```

### Calculating Pearson r

On each chart, x is the cycle cost and y is the common count or its average. Calculate the means and sums over all points on that chart.

```text
for each chart:
    r = sum((x - mean(x)) * (y - mean(y)))
        / sqrt(sum((x - mean(x))^2) * sum((y - mean(y))^2))
    show r above the chart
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
