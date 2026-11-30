"""Autonomous strategy discovery: research, hypothesise, test, study, refine, report.

The agent proposes only declarative ``StrategySpec`` data.  It never imports a broker, an order
path, or a risk/gate writer; every candidate is judged by the existing Strategy Lab pipeline and
its Gate 1 rules, and the agent can only report.
"""
