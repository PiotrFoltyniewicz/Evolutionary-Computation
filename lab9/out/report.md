# Lab 9 - Hybrid evolutionary algorithm

Authors - Piotr Foltyniewicz 160295, Jakub Adamski 160291

## Problem description

Select 100 distinct nodes from 200 and arrange them in a closed cycle. Minimize selected-node costs plus rounded Euclidean edge lengths, including the closing edge. Node IDs are zero-based row indices. Distances are rounded to the nearest integer, with halves rounded upward.

```text
F(S) = sum(cost[S[i]] + dist(S[i], S[(i+1) mod 100]), i=0..99)
```

## Pseudocode

### Hybrid evolutionary algorithm

Each run uses one recombination operator. HEA1 connects common subpaths at random. All HEA2 runs repair the nodes shared by both parents. The variants labeled "without LS" skip local search on offspring. All five variants use local search during initialization. LS modifies its argument and returns its objective.

The original three variants replace the worst member. We have observed that HEA2 causes premature convergence so there are two additional HEA2 runs use restricted tournament selection for replacement. In every variant, two distinct parents are drawn uniformly from the population.

```text
HEA(operator, useLS, useRTS, cycleRepair, rng, T)
    deadline = NOW() + T
    P = INITIAL_POPULATION(rng, deadline)
    iterations = 0
    replacements = 0

    while NOW() < deadline
        A, B = SAMPLE_WITHOUT_REPLACEMENT(P, 2, rng)
        if operator == 1
            child = RANDOM_PATHS(A, B, rng)
        else
            child = ORDERED_REPAIR(A, B, cycleRepair, rng)

        if useLS
            value = LS(child)
        else
            value = F(child)

        iterations += 1
        if value in OBJECTIVES(P)
            continue

        if useRTS
            competitor = MOST_SIMILAR(P, child)
        else
            competitor = member of P with maximum objective

        if value < F(competitor)
            REPLACE(P, competitor, child)
            replacements += 1

    best = member of P with minimum objective
    return best, F(best), iterations, replacements
```

### Initial population

All variants start with 20 local optima. Two solutions with equal objective values count as duplicates. The time budget includes initialization.

```text
INITIAL_POPULATION(rng, deadline)
    P = empty population
    while SIZE(P) < 20
        if NOW() >= deadline
            report initialization failure and stop
        S = first 100 nodes of SHUFFLE([0,...,199], rng)
        value = LS(S)
        if value not in OBJECTIVES(P)
            ADD(P, S)
    return P
```

### Operator 1 - Random connection of common subpaths

Treat edges as undirected and include the closing edge of each cycle. Start scanning just after an edge that the parents do not share. This keeps a shared path intact even when it crosses position zero.

```text
RANDOM_PATHS(A, B, rng)
    common = SET(A) intersect SET(B)
    shared = EDGES(A) intersect EDGES(B)
    if SIZE(shared) == 100
        return COPY(A)

    cut = first edge of A outside shared
    paths = empty list
    for v in A in cyclic order starting just after cut
        if v not in common
            continue
        u = PREDECESSOR(A, v)
        if EDGE(u, v) not in shared
            APPEND(paths, empty path)
        APPEND(LAST(paths), v)

    available = {0,...,199} minus common
    missing = 100 - SIZE(common)
    for v in SAMPLE_WITHOUT_REPLACEMENT(available, missing, rng)
        APPEND(paths, [v])

    child = empty list
    for path in SHUFFLE(paths, rng)
        if FAIR_COIN(rng) == HEADS # 50% chance for reverse
            REVERSE(path)
        EXTEND(child, path)
    return child
```

### Operator 2 - Common nodes and weighted-regret repair

The first parent determines the cyclic order and direction of the surviving nodes. Repair can insert new nodes between them. If no nodes survive, one random node from the first parent seeds repair.

```text
ORDERED_REPAIR(A, B, cycleRepair, rng)
    child = [v for v in A where v in SET(B)]
    if LENGTH(child) == 0
        APPEND(child, RANDOM_ELEMENT(A, rng))
    if cycleRepair == false
        offset = uniform integer in [0, LENGTH(child) - 1]
        ROTATE(child, offset)
    REPAIR(child, cycleRepair)
    return child
```

### Restricted tournament selection

##### Problem
Operator 2 keeps every shared node. When parents share 98 of 100 nodes, repair inserts only two nodes. Repeatedly combining similar parents can therefore limit exploration and this causes premature convergence.

The tournament covers all 20 individuals. Similarity counts common nodes regardless of traversal order. After any offspring local search, the child competes with the most similar individual. Ties favor replacing the more expensive individual. A child must improve on its competitor and have a unique objective.

```text
MOST_SIMILAR(P, child)
    selected = SET(child)
    maxShared = -1
    closest = NONE

    for S in P
        shared = SIZE(SET(S) intersect selected)
        if shared > maxShared
            maxShared = shared
            closest = S
        else if shared == maxShared and F(S) > F(closest)
            closest = S

    return closest
```

This rule can retain a relatively expensive solution with a distinct set of nodes. The best objective can only improve or stay unchanged, but the population may no longer contain the 20 cheapest distinct objectives seen so far.

### Weighted-regret repair

TSPA uses cycle insertion, including the closing edge. TSPB uses open-path insertion, including both endpoints. Inserting a node costs its node cost plus the change in edge length. If only one position exists, regret is zero.

```text
REPAIR(S, cycle)
    available = {0,...,199} minus SET(S)
    while LENGTH(S) < 100
        bestScore = infinity
        for v in available in increasing node-ID order
            positions = cycle edges if cycle else all path positions
            b1, b2, position = TWO_BEST_INSERTIONS(S, v, positions)
            regret = 0 if b2 is missing else b2 - b1
            score = 0.5 * b1 - 0.5 * regret
            if score < bestScore
                bestScore = score
                chosen = v
                chosenPosition = position
        INSERT(S, chosenPosition, chosen)
        REMOVE(available, chosen)
    return F(S)
```

### Steepest local search

The move list contains improving node replacements and 2-opt moves. When no stored move applies, rebuild the list before declaring a local optimum.

```text
LS(S)
    value = F(S)
    LM = GENERATE_ALL_IMPROVING_MOVE_DESCRIPTORS(S)
    loop
        move = TAKE_LOWEST_DELTA_APPLICABLE_MOVE(LM, S)
        if move == NONE
            LM = GENERATE_ALL_IMPROVING_MOVE_DESCRIPTORS(S)
            move = TAKE_LOWEST_DELTA_APPLICABLE_MOVE(LM, S)
            if move == NONE
                return value
        APPLY(move, S)
        value += move.delta
        REFRESH_NODE_POSITIONS(S)
```

## Results

Each variant ran 20 times per instance. All five variants used the same seeds for corresponding runs. The mean runtime of 400-start MSLS set the time budget. Each run completed its final iteration. Baseline results come from Labs 6 and 7.

### Objective function values

Entries show mean (minimum - maximum). Lower values are better. Bold marks the lowest mean and minimum within HEA and within the previous methods.

| Method | TSPA | TSPB |
|---|---:|---:|
| HEA1 | **71585.90** (**71484** - 71772) | **48555.35** (48308 - 48829) |
| HEA2 | 72501.80 (71981 - 73138) | 48806.15 (48371 - 49188) |
| HEA2 without LS | 72710.80 (72066 - 73191) | 49325.75 (48623 - 49840) |
| HEA2 RTS | 72321.15 (71823 - 72690) | 48660.65 (**48237** - 49143) |
| HEA2 RTS without LS | 72584.00 (72066 - 73193) | 49049.05 (48433 - 49464) |
| MSLS (lab 6) | 73608.50 (73386 - 74027) | 50296.75 (49926 - 50760) |
| ILS (lab 6) | **71695.15** (**71534** - 71998) | **48346.10** (**48152** - 48551) |
| LNS Random Nodes (lab 7) | 72274.55 (71735 - 72980) | 49168.25 (48472 - 50030) |
| LNS Random Nodes + LS (lab 7) | 72194.65 (71746 - 72912) | 48952.40 (48228 - 49676) |
| LNS Single Subpath (lab 7) | 72241.60 (71827 - 73064) | 49588.05 (49016 - 50597) |
| LNS Single Subpath + LS (lab 7) | 72097.80 (71827 - 72969) | 48792.25 (48379 - 49537) |
| LNS Multiple Subpaths (lab 7) | 71780.90 (71704 - 71858) | 49003.65 (48466 - 49939) |
| LNS Multiple Subpaths + LS (lab 7) | 71715.50 (71650 - 71870) | 48578.55 (48218 - 49260) |

### Running times

Mean milliseconds per complete run.

| Method | TSPA | TSPB |
|---|---:|---:|
| HEA1 | 850.018036 | 834.988018 |
| HEA2 | 849.899506 | 834.830882 |
| HEA2 without LS | 849.813969 | 834.747748 |
| HEA2 RTS | 849.929572 | 835.088220 |
| HEA2 RTS without LS | 849.936938 | 834.988093 |
| MSLS (lab 6) | 849.712655 | 834.701505 |
| ILS (lab 6) | 850.016989 | 834.894892 |
| LNS Random Nodes (lab 7) | 850.340871 | 835.192614 |
| LNS Random Nodes + LS (lab 7) | 850.271179 | 835.641578 |
| LNS Single Subpath (lab 7) | 850.351831 | 835.249443 |
| LNS Single Subpath + LS (lab 7) | 850.318938 | 835.420002 |
| LNS Multiple Subpaths (lab 7) | 850.446852 | 835.212920 |
| LNS Multiple Subpaths + LS (lab 7) | 850.570457 | 835.251685 |

### Number of main-loop iterations

One iteration produces one offspring. Entries show mean (minimum - maximum).

| Method | TSPA | TSPB |
|---|---:|---:|
| HEA1 | 1647.60 (1118 - 2102) | 1357.20 (1050 - 1787) |
| HEA2 | 2489.90 (1823 - 3132) | 3181.30 (2364 - 3787) |
| HEA2 without LS | 4712.50 (3383 - 7736) | 12610.45 (8164 - 20705) |
| HEA2 RTS | 1604.60 (1354 - 1820) | 1285.75 (1068 - 1401) |
| HEA2 RTS without LS | 2314.45 (2055 - 2620) | 1773.90 (1546 - 1973) |

### Population replacements

Entries show mean replacements per run and the percentage of all offspring accepted across the 20 runs. A replacement can leave the best cost unchanged. We see that HEA2 has very low offspring acceptance rate, so that was the motivation to introduce diversification preservation mechanism.

| Method | TSPA | TSPB |
|---|---:|---:|
| HEA1 | 253.60 (15.39%) | 219.30 (16.16%) |
| HEA2 | 46.00 (1.85%) | 109.30 (3.44%) |
| HEA2 without LS | 46.05 (0.98%) | 104.50 (0.83%) |
| HEA2 RTS | 88.30 (5.50%) | 124.50 (9.68%) |
| HEA2 RTS without LS | 92.85 (4.01%) | 132.75 (7.48%) |

## Best solutions and visualizations

### TSPA

#### HEA1

Objective **71484**, run **9** (zero-based).

![TSPA - HEA1](generated/TSPA_HEA1.png)

**Solution node order**

```text
168  63 149 116  60  31  48  80  91 157
 71   4  76 132 180  28 102 185  35 156
 51  16  67 144 140  53 179  52 177  36
131  33   9  54   8 174  85  93  50   3
169   1 164 186 136 184 178  29 101 147
 47 130 159 146 170 153 193  78  88 107
 64  57 182 151  42  89 113 106 150 176
 72 134  84  58 158 192 181 114 135  73
 45  87 141  30 187 189   2 171 104 129
 69 127  97 160  83 123 100 152 108  49
```

#### HEA2

Objective **71981**, run **13** (zero-based).

![TSPA - HEA2](generated/TSPA_HEA2.png)

**Solution node order**

```text
180  28  87 141  30 187 189   2 171  92
 69 127  97 160 123 100 152 108  49 168
 63 149 116  60  31  48  80  91 157  71
132  76   4 112 139  51  16  67 144 140
 53 179  52 177  36 131  33   9  54   8
174 176 150 151  42  89 113 106  93  50
  3 169   1  85 142 164 186 136 184 178
 29 101 147  47 130 159 146 170 153 193
 78  88 107  64  57 182 111 192 158 134
 84  58 181 114 135  73  45 185  35 156
```

#### HEA2 without LS

Objective **72066**, run **1** (zero-based).

![TSPA - HEA2 without LS](generated/TSPA_HEA2%20without%20LS.png)

**Solution node order**

```text
 30 187 189   2 171  92  69 127  97 168
116 149  63  11  49 160 123 100 152 108
 60  31  48  80  91 157  71   4  76 132
180  28 156  35  51  16  67 144 140  53
179  52 177  36 131  33   9  54   8 142
164 186 136 184 178  29 101   1 169   3
 50  93  47 130 159 146 170 153 193  78
 88 107  64  57 182 111 192 158 138 151
 42  89 113 106 150 174 176  72 134  84
 58 181 114 135  73  45 185 102  87 141
```

#### HEA2 RTS

Objective **71823**, run **6** (zero-based).

![TSPA - HEA2 RTS](generated/TSPA_HEA2%20RTS.png)

**Solution node order**

```text
 93 130 159 146 170 153 193  78  88 107
 64  57 182 138 151  42  89 106 150 174
176  72 134  84  58 158 192 181 114 135
 73  45 185  87 141  30 187 189   2 171
 92 104 129  69 127  97 168 116 149  63
 11  49 152 108  60  31  48  80  91 157
 71   4  76 132  90 123  83 160 180  28
 35  51  16  67 144 140  53 179  52 177
 36 131  33   9  54   8 142 164 186 136
184 178  29 101 147  47   1 169   3  50
```

#### HEA2 RTS without LS

Objective **72066**, run **1** (zero-based).

![TSPA - HEA2 RTS without LS](generated/TSPA_HEA2%20RTS%20without%20LS.png)

**Solution node order**

```text
 30 187 189   2 171  92  69 127  97 168
116 149  63  11  49 160 123 100 152 108
 60  31  48  80  91 157  71   4  76 132
180  28 156  35  51  16  67 144 140  53
179  52 177  36 131  33   9  54   8 142
164 186 136 184 178  29 101   1 169   3
 50  93  47 130 159 146 170 153 193  78
 88 107  64  57 182 111 192 158 138 151
 42  89 113 106 150 174 176  72 134  84
 58 181 114 135  73  45 185 102  87 141
```

### TSPB

#### HEA1

Objective **48308**, run **7** (zero-based).

![TSPB - HEA1](generated/TSPB_HEA1.png)

**Solution node order**

```text
 30 183 189  69 160 172 136 133 120   8
117  72  46  86 184   3 151  27  76  66
 67  24  34 152 181 167  73  59  85  51
 82  87 179  88  99 171  17  74  20   2
 14 153 182  52  90 129 127  80 192 162
 54  10 114 196  61 105  94  81 187  70
190  57  89  48  96 198 121  42 147 116
 37 146  13 149  28 145 158 177 125 170
115   6  29 132 197  36 175 134  45 157
 60  40  71 155  97 154 140  47  38  21
```

#### HEA2

Objective **48371**, run **16** (zero-based).

![TSPB - HEA2](generated/TSPB_HEA2.png)

**Solution node order**

```text
162  76 185  57  89 156  48  96 198 121
 42 147 116  37 146  13 149  28 145 158
177 125 170 115 180   6  29 132 197  36
 62 175 134  45 157  60  71 155  40  64
 47 140 154  38  21  30 183 189  69 160
172 136 133 120   8 117  72  46 184   3
151  98  34  24  67 152 181 167  73  59
 85  51  82  87 179  88  99 171  17  74
 20   2  14 153  90 129  80 127  10 114
196  61 105  94  81 190  70 187  54 192
```

#### HEA2 without LS

Objective **48623**, run **19** (zero-based).

![TSPB - HEA2 without LS](generated/TSPB_HEA2%20without%20LS.png)

**Solution node order**

```text
 80 182 153  74  20  14   2  17 171  99
 88 179  87  82  85  59  73  51 167 181
152  34  24  67  66  27 151   3 184  46
 72 120 133 136 172 160  69 189 183  30
 21  38 154 140  47  64  40 155  71  60
157  45 134 175  62  36 197 132  29   6
180 115 170 125 177  65 145  28 149  13
146  37 116 147  50 121 198  96  48 156
 89  57 185  76 162 192  54 187  70 190
 81  94 105  61 196 114  10  90 129 127
```

#### HEA2 RTS

Objective **48237**, run **17** (zero-based).

![TSPB - HEA2 RTS](generated/TSPB_HEA2%20RTS.png)

**Solution node order**

```text
 30  21  38  47 140 154  97 155  71  40
 60 157  45 134 175  62  36 197 132  29
  6 180 115 170 125 177 158 145  28 149
 13 146  37 116 147  42 121 198  96  48
156  89  57 185  76 162 192  54 187  70
190  81  94 105  61 196 114  10  90 129
127  80 182 153  14   2  20  74  17 171
 99  67  24  34 152 181 179  87  82  51
 85  59  73 167  98 151   3 184  46  72
117   8 120 133 136 172 160  69 189 183
```

#### HEA2 RTS without LS

Objective **48433**, run **8** (zero-based).

![TSPB - HEA2 RTS without LS](generated/TSPB_HEA2%20RTS%20without%20LS.png)

**Solution node order**

```text
121 198  96  48 156  89  57 185  76 104
190  70  81  94 105  61 196 114  10  78
 54 162 192  80 127 129  90 153  20  14
  2  74  17 171  99  88  87  82 179  51
 85  59  73 167 181 152  34  24  67  66
 27   3 184 151  69 160 172 136   8 117
 46  72 120 133 183  30  21  38  47 140
154  26 125 170 115 155  71  40  60 157
 45 134 175  62  36 197   6  29 132 103
178  65 145  28 149  13 146  37 116 147
```

## Source code

- [Hybrid evolutionary algorithm and recombination operators](../src/hea.cpp)
- [Experiment runner](../src/lab9_experiment.cpp)
- [Weighted-regret repair](../../lab2/src/lab2_methods.cpp)
- [Move-list steepest local search](../../lab5/src/move_list_search.cpp)
- [Validation and report generator](../src/create_report.py)
- [MSLS and ILS results](../../lab6/out/generated/summary.csv)
- [LNS results](../../lab7/out/generated/summary.csv)
- [Full HEA results](generated/results.csv)

## Conclusions

HEA1 achieved the lowest mean objective among the five HEA variants on both instances. The table compares HEA1 with MSLS, ILS and the LNS variant with the lowest mean on each instance.
| HEA1 mean compared with | TSPA | TSPB |
|---|---:|---:|
| MSLS | 2.748% lower | 3.462% lower |
| ILS | 0.152% lower | 0.433% higher |
| Best LNS variant | 0.181% lower | 0.048% lower |

On TSPA, applying local search after HEA2 repair reduced the mean cost by 209.00 points and won 15 of 20 paired runs.

On TSPB, applying local search after HEA2 repair reduced the mean cost by 519.60 points and won 19 of 20 paired runs.

With RTS, the mean cost for HEA2 was 180.65 points lower on TSPA and 145.50 points lower on TSPB.

With RTS, the mean cost for HEA2 without LS was 126.80 points lower on TSPA and 276.70 points lower on TSPB.

HEA1 achieved the lowest overall mean on TSPA. ILS retained the lowest mean on TSPB. The runs recorded total replacements but did not track population similarity or the last improvement time. These results measure solution quality and cannot establish whether RTS prevented premature convergence.

All 200 cycles passed independent feasibility and objective checks. The 120 cycles returned by variants with offspring local search also had no improving replacement or 2-opt move.
