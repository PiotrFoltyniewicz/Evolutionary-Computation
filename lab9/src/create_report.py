"""Run after make run-lab9. To reuse the original runs, execute
./lab9/out/main --rts-only followed by
python3 lab9/src/create_report.py --merge-rts --markdown-only.
"""
from __future__ import annotations

import csv
import math
import os
import re
import sys
import tempfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import quote, unquote
from xml.sax.saxutils import escape

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "ec-matplotlib"))
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "common" / "src"))
from visualize_experiments import plot_solution, read_nodes, read_results, read_summary

OUT = REPO / "lab9" / "out"
GENERATED = OUT / "generated"
INSTANCES = ("TSPA", "TSPB")
METHODS = ("HEA1", "HEA2", "HEA2 without LS", "HEA2 RTS", "HEA2 RTS without LS")



def require(condition, message):
    if not condition:
        raise ValueError(message)


def formatted(value, places=2):
    return format(Decimal(str(value)).quantize(
        Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), f".{places}f")


def has_improving_move(solution, nodes, distances):
    """Independently check the complete replacement and 2-opt neighborhood."""
    outside = set(range(200)) - set(solution)
    for i, node in enumerate(solution):
        left, right = solution[i - 1], solution[(i + 1) % 100]
        removed = distances[left][node] + distances[node][right] + nodes[node][2]
        if any(distances[left][new] + distances[new][right] + nodes[new][2] < removed
               for new in outside):
            return True
    for i in range(100):
        a, b = solution[i], solution[(i + 1) % 100]
        for j in range(i + 2, 100):
            if i == 0 and j == 99:
                continue
            c, d = solution[j], solution[(j + 1) % 100]
            if distances[a][c] + distances[b][d] < distances[a][b] + distances[c][d]:
                return True
    return False


def table(header, rows):
    return ["| " + " | ".join(header) + " |", "|---|---:|---:|",
            *("| " + " | ".join(row) + " |" for row in rows), ""]


def save_best_and_plots(groups):
    lines = ["## Best solutions and visualizations", ""]
    with (GENERATED / "best_solutions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["instance", "method", "run", "objective", "solution"])
        for instance in INSTANCES:
            lines += [f"### {instance}", ""]
            nodes = read_nodes(REPO / "common/data" / f"{instance}.csv")
            for method in METHODS:
                best = min(groups[(instance, method)], key=lambda row: (row["objective"], int(row["run"])))
                image_name = f"{instance}_{method}.png"
                plot_solution(nodes, best, GENERATED / image_name, f"{instance} - {method}")
                writer.writerow([instance, method, best["run"], best["objective"],
                                 " ".join(map(str, best["solution"]))])
                lines += [f"#### {method}", "",
                          f"Objective **{best['objective']}**, run **{best['run']}** (zero-based).", "",
                          f"![{instance} - {method}](generated/{quote(image_name)})", "",
                          "**Solution node order**", "", "```text"]
                lines += [" ".join(f"{node:3d}" for node in best["solution"][start:start + 10])
                          for start in range(0, 100, 10)]
                lines += ["```", ""]
    return lines


def render_pdf(markdown, output):
    """Render the report with compact tables and one page per plotted best solution."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.utils import ImageReader
    from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph,
                                   Preformatted, SimpleDocTemplate, Table, TableStyle)

    width = 511
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("ReportTitle", parent=styles["Title"], fontSize=22, leading=26, spaceAfter=15))
    styles.add(ParagraphStyle("ReportBody", parent=styles["BodyText"], fontSize=9, leading=12.5, spaceAfter=7))
    styles.add(ParagraphStyle("ReportList", parent=styles["BodyText"], fontSize=8, leading=9.5, spaceAfter=2))
    styles.add(ParagraphStyle("ReportCode", fontName="Courier", fontSize=9, leading=11.5,
                              leftIndent=9, borderPadding=8, backColor=colors.HexColor("#f2f5f7"), spaceAfter=10))
    styles.add(ParagraphStyle("ReportCell", fontName="Helvetica", fontSize=7.5, leading=10))
    styles.add(ParagraphStyle("ReportHeadCell", parent=styles["ReportCell"], textColor=colors.white))
    styles.add(ParagraphStyle("ReportCaption", parent=styles["ReportBody"], alignment=TA_CENTER, fontSize=8))
    for name, size in (("Heading1", 15), ("Heading2", 12), ("Heading3", 11)):
        styles[name].fontSize = size
        styles[name].leading = size + 3
        styles[name].spaceBefore = 11
        styles[name].spaceAfter = 7

    def inline(text):
        text = escape(text)
        text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m:
                      f'<link href="{m.group(2)}" color="#145e96">{m.group(1)}</link>'
                      if m.group(2).startswith("https://") else m.group(1), text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        return re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', text)

    story = []
    lines = markdown.splitlines()
    i = 0
    current_instance = ""
    best_section = False
    best_count = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            require(all(len(row) <= 92 for row in code), "PDF code line too long")
            # Keep each algorithm/solution block intact.
            story.append(KeepTogether([Preformatted("\n".join(code), styles["ReportCode"])]))
            i += 1
            continue
        if line.startswith("|"):
            table_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", cell) for cell in row):
                    table_rows.append(row)
                i += 1
            columns = len(table_rows[0])
            col_widths = [235, 138, 138] if columns == 3 else [76, 145, 145, 145]
            cells = [[Paragraph(inline(cell), styles["ReportHeadCell" if r == 0 else "ReportCell"])
                      for cell in row] for r, row in enumerate(table_rows)]
            table = Table(cells, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173e59")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f7")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor("#173e59")),
            ]))
            story.append(table)
            continue
        if line.startswith("!["):
            match = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", line)
            path = OUT / unquote(match[2])
            image_width, image_height = ImageReader(str(path)).getSize()
            display_width = min(width, 470)
            story.append(Image(str(path), width=display_width,
                               height=display_width * image_height / image_width))
            i += 1
            continue
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            heading = line[level:].strip()
            if heading.startswith("Operator 1 -") or heading == "Weighted-regret repair":
                story.append(CondPageBreak(700))
            if level == 2:
                best_section = heading == "Best solutions and visualizations"
                current_instance = ""
                if heading in ("Results", "Best solutions and visualizations", "Source code"):
                    # Avoid a blank page if the previous flowable just filled one.
                    story.append(CondPageBreak(700))
            if best_section and level == 3:
                current_instance = heading
                i += 1
                continue
            if best_section and level == 4:
                if best_count:
                    story.append(PageBreak())
                best_count += 1
                heading = f"{current_instance}: {heading}"
                level = 3
            style = "ReportTitle" if level == 1 else f"Heading{min(level - 1, 3)}"
            story.append(Paragraph(inline(heading), styles[style]))
            i += 1
            continue
        paragraph = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "```", "![", "- ")):
            paragraph.append(lines[i].strip())
            i += 1
        text = " ".join(paragraph)
        is_list = text.startswith("- ")
        if is_list:
            text = "&#8226; " + inline(text[2:])
        else:
            text = inline(text)
        story.append(Paragraph(text, styles["ReportList" if is_list else "ReportBody"]))

    def footer(canvas, doc):
        canvas.setStrokeColor(colors.HexColor("#cbd5dc"))
        canvas.line(42, 34, 553, 34)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#526675"))
        canvas.drawString(42, 22, "Evolutionary Computation | Lab 9 | Hybrid evolutionary algorithm")
        canvas.drawRightString(553, 22, str(doc.page))

    document = SimpleDocTemplate(str(output), pagesize=(595, 842), rightMargin=42, leftMargin=42,
                                 topMargin=38, bottomMargin=46,
                                 title="Lab 9: Hybrid evolutionary algorithm",
                                 author="Piotr Foltyniewicz, Jakub Adamski")
    document.build(story, onFirstPage=footer, onLaterPages=footer)


def validate(groups, summaries):
    for index, instance in enumerate(INSTANCES):
        nodes = read_nodes(REPO / "common/data" / f"{instance}.csv")
        distances = [[int(math.hypot(x - u, y - v) + 0.5) for u, v, _ in nodes]
                     for x, y, _ in nodes]
        for method in METHODS:
            runs = groups[instance, method]
            require([int(r["run"]) for r in runs] == list(range(20)), "Incomplete runs")
            for row in runs:
                cycle = row["solution"]
                require(len(cycle) == len(set(cycle)) == 100 and set(cycle) <= set(range(200)),
                        "Invalid cycle")
                value = sum(nodes[b][2] + distances[a][b] for a, b in zip(cycle[-1:] + cycle, cycle))
                require(value == row["objective"] <= int(row["initial_objective"]), "Invalid cost")
                require(int(row["seed"]) == 20261117 + 1000 * index + int(row["run"]), "Seed")
                require(float(row["time_ms"]) >= float(row["time_budget_ms"]) ==
                        summaries[instance, "MSLS"]["average_time_ms"], "Time budget")
                offspring_ls = 0 if method.endswith("without LS") else int(row["iterations"])
                require(int(row["ls_runs"]) - offspring_ls >= 20, "Missing local searches")
                if offspring_ls:
                    require(not has_improving_move(cycle, nodes, distances), "Improving move found")
            values = [r["objective"] for r in runs]
            summary = summaries[instance, method]
            require((min(values), max(values), sum(values) / 20) ==
                    (summary["min"], summary["max"], summary["average"]), "Incorrect summary")


def main():
    groups = read_results(GENERATED / "results.csv")
    summaries = {}
    for lab in ("lab6", "lab7", "lab9"):
        summaries.update(read_summary(REPO / lab / "out/generated/summary.csv"))
    if "--merge-rts" in sys.argv:
        extra = OUT / "rts"
        rts_groups = read_results(extra / "results.csv")
        rts_summary = read_summary(extra / "summary.csv")
        expected = {(i, m) for i in INSTANCES for m in METHODS[3:]}
        require(set(rts_groups) == set(rts_summary) == expected, "Incomplete RTS experiment")
        groups.update(rts_groups)
        summaries.update(rts_summary)
    validate(groups, summaries)
    lines = """# Lab 9 - Hybrid evolutionary algorithm

Authors - Piotr Foltyniewicz 160295, Jakub Adamski 160291

## Problem description

Select 100 distinct nodes from 200 and arrange them in a closed cycle. Minimize selected-node costs plus rounded Euclidean edge lengths, including the closing edge. Node IDs are zero-based row indices. Distances are rounded to the nearest integer, with halves rounded upward.

```text
F(S) = sum(cost[S[i]] + dist(S[i], S[(i+1) mod 100]), i=0..99)
```

## Pseudocode

### Hybrid evolutionary algorithm

Each run uses one recombination operator. HEA1 connects common subpaths at random. All HEA2 runs repair the nodes shared by both parents. The variants labeled "without LS" skip local search on offspring. All five variants use local search during initialization. LS modifies its argument and returns its objective.

The original three variants replace the worst member. The two additional HEA2 runs use restricted tournament selection (RTS) for replacement. In every variant, two distinct parents are drawn uniformly from the population.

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
        if FAIR_COIN(rng) == HEADS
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
Operator 2 keeps every shared node. When parents share 98 of 100 nodes, repair inserts only two nodes. Repeatedly combining similar parents can therefore limit exploration.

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

""".splitlines()

    previous = [m for i, m in summaries if i == "TSPA" and m not in METHODS]
    methods = [*METHODS, *previous]

    def label(m):
        if m in METHODS:
            return m
        return m + (" (lab 7)" if m.startswith("LNS") else " (lab 6)")

    def interval(i, m, suffix=""):
        row = summaries[i, m]
        avg = formatted(row["average" + suffix])
        low = str(row["min" + suffix])
        if not suffix:
            group = METHODS if m in METHODS else previous
            if row["average"] == min(summaries[i, x]["average"] for x in group):
                avg = f"**{avg}**"
            if row["min"] == min(summaries[i, x]["min"] for x in group):
                low = f"**{low}**"
        return f"{avg} ({low} - {row['max' + suffix]})"

    for title, caption, names, cell in [
        ("", "", methods, interval),
        ("Running times", "Mean milliseconds per complete run.", methods,
         lambda i, m: formatted(summaries[i, m]["average_time_ms"], 6)),
        ("Number of main-loop iterations", "One iteration produces one offspring. Entries show "
         "mean (minimum - maximum).", METHODS, lambda i, m: interval(i, m, "_iterations")),
    ]:
        if title:
            lines += ["### " + title, "", caption, ""]
        lines += table(["Method", *INSTANCES], [[label(m), *(cell(i, m) for i in INSTANCES)]
                                                for m in names])

    lines += ["### Effect of restricted tournament selection", "",
              "Each comparison uses the same 20 seeds with and without RTS. A win means "
              "that RTS returned a lower cost. The difference is the RTS mean minus the "
              "original HEA2 mean, so negative values favor RTS.", ""]
    comparisons = []
    for original, rts in zip(METHODS[1:3], METHODS[3:]):
        row = [rts + " (difference, wins)"]
        for i in INSTANCES:
            pairs = list(zip(groups[i, original], groups[i, rts]))
            require(all(a["seed"] == b["seed"] and a["initial_objective"] == b["initial_objective"]
                        for a, b in pairs), "Unmatched RTS starts")
            wins = sum(b["objective"] < a["objective"] for a, b in pairs)
            delta = summaries[i, rts]["average"] - summaries[i, original]["average"]
            row.append(f"{formatted(delta)}, {wins}/20")
        comparisons.append(row)
    lines += table(["Variant", *INSTANCES], comparisons)
    lines += ["### Population replacements", "",
              "Entries show mean replacements per run and the percentage of all offspring "
              "accepted across the 20 runs. A replacement can leave the best cost unchanged.", ""]

    def replacements(i, m):
        runs = groups[i, m]
        accepted = sum(int(r["replacements"]) for r in runs)
        total = sum(int(r["iterations"]) for r in runs)
        return f"{formatted(accepted / len(runs))} ({formatted(100 * accepted / total)}%)"

    lines += table(["Method", *INSTANCES],
                   [[m, *(replacements(i, m) for i in INSTANCES)] for m in METHODS])
    if "--merge-rts" in sys.argv:
        for name in ("results.csv", "summary.csv"):
            target = GENERATED / name
            original = target.read_text().splitlines()
            extra_rows = (extra / name).read_text().splitlines()
            require(original[0] == extra_rows[0], "CSV header mismatch")
            kept = [line for line in original if line.split(",")[1] not in METHODS[3:]]
            target.write_text("\n".join(kept + extra_rows[1:]) + "\n")
    lines += save_best_and_plots(groups)
    lines += """## Source code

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
""".splitlines()

    def compare(i, baseline):
        diff = 100 * (summaries[i, "HEA1"]["average"] / summaries[i, baseline]["average"] - 1)
        return f"{formatted(abs(diff), 3)}% {'lower' if diff < 0 else 'higher'}"

    lns = [m for m in previous if m.startswith("LNS")]
    lines += table(["HEA1 mean compared with", *INSTANCES], [
        [name, *(compare(i, min(group, key=lambda m: summaries[i, m]["average"]))
                 for i in INSTANCES)]
        for name, group in [("MSLS", ["MSLS"]), ("ILS", ["ILS"]), ("Best LNS variant", lns)]
    ])
    for i in INSTANCES:
        with_ls = groups[i, "HEA2"]
        without_ls = groups[i, "HEA2 without LS"]
        wins = sum(a["objective"] < b["objective"] for a, b in zip(with_ls, without_ls))
        gain = summaries[i, METHODS[2]]["average"] - summaries[i, "HEA2"]["average"]
        lines += [f"On {i}, applying local search after HEA2 repair reduced the mean cost by "
                  f"{formatted(gain)} points and won {wins} of 20 paired runs.", ""]

    for original, rts in zip(METHODS[1:3], METHODS[3:]):
        changes = []
        for i in INSTANCES:
            delta = summaries[i, rts]["average"] - summaries[i, original]["average"]
            direction = "lower" if delta < 0 else "higher"
            changes.append(f"{formatted(abs(delta))} points {direction} on {i}")
        lines += [f"With RTS, the mean cost for {original} was " + " and ".join(changes) + ".", ""]

    lines += ["HEA1 achieved the lowest overall mean on TSPA. ILS retained the lowest mean "
              "on TSPB. The runs recorded total replacements but did not track population "
              "similarity or the last improvement time. These results measure solution quality "
              "and cannot establish whether RTS prevented premature convergence.", "",
              "All 200 cycles passed independent feasibility and objective checks. The 120 "
              "cycles returned by variants with offspring local search also had no improving "
              "replacement or 2-opt move.", ""]
    markdown = "\n".join(lines)
    (OUT / "report.md").write_text(markdown, encoding="utf-8")
    if "--markdown-only" not in sys.argv:
        render_pdf(markdown, OUT / "report.pdf")


if __name__ == "__main__":
    main()
