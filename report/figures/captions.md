# Figure captions

## Figure 1: `fig1_architecture.png`

**Figure 1. SecureAccess architecture.** Three authorization strategies sit behind one common interface (check, lookup, expand and the mutations) and share one source of truth: an entity registry, time-stamped relationship tuples, and namespace rules stored as data. Strategy A answers each check by traversing the tuples with a recursive CTE. Strategy B precomputes every effective permission into a closure table. Strategy C flattens the same graph into conventional RBAC roles. B and C update their derived tables in the same transaction as each tuple change. Every strategy must agree with an independent Python oracle.

## Figure 2: `fig2_seed_check.png`

**Figure 2. Evaluating check(user, viewer, Document 101) on the seed graph.** Arrows are relationship tuples, labelled with the namespace rewrite rule that follows them. A document's viewers include its parent folder's viewers (tuple_to_userset). Project Alpha's viewers are engineering's members (a userset tuple), and its owner is also a viewer (computed_userset). So Gaurav is allowed by two paths, Rahul by one, and Priya by none, because hr reaches only Project Beta. Depth counts tuple edges followed; computed_userset hops cost nothing.

## Figure 3: `fig3_check_latency.png`

**Figure 3. Check latency by path depth at scale M.** Lines show the median latency of ALLOW checks by path depth; diamonds show DENY checks; bands and error bars span the medians of the three repetitions. Scale M is the largest scale at which all three strategies were built for every shape. Data: the Phase 7 run, `results/raw/M_<shape>/reads.csv.gz`; the plotted medians are in `fig3_check_latency_values.csv`. The numbers are discussed, with their sources and battery marks, in `report/report.md` (Check latency).

Regenerate all three figures with `python scripts/make_report_figures.py --results results`.
