import os
import asyncio
from pathlib import Path

os.environ.setdefault("LANGGRAPH_STRICT_MSGPACK", "true")


async def run():
    # Local imports, not module-level: config.py's checkpointer needs a
    # running event loop to construct (asyncio.get_running_loop() at
    # AsyncSqliteSaver init) — importing this chain before asyncio.run()
    # has started the loop raises RuntimeError. See config.py's docstring.
    from agents.cost_tracker import export_global_log, global_summary
    from chat import chat, has_incomplete_run, resume_from_crash
    from config import config, memory
    from graphs.startup_graph import graph

    try:
        await memory.setup()

        if await has_incomplete_run():
            # A prior run left pending work — either it crashed mid-node, or
            # the process died before the user answered a question. Either
            # way, continue from the last checkpoint instead of starting
            # over and re-paying for every already-completed LLM call.
            print("Found an interrupted previous run — resuming from the last completed step.\n")
            result = await resume_from_crash()
        else:
            result = await chat("I want to build an AI doctor for villages.")
        print(result)

        while True:
            snapshot = await graph.aget_state(config)

            if not snapshot.interrupts:
                print("Conversation finished!")
                break

            # Print the current question
            print("\n🤖", snapshot.interrupts[0].value)

            # Take user input
            try:
                answer = input("You: ")
            except EOFError:
                # stdin closed (e.g. terminal killed) mid-question — the
                # answer was never given, so there's nothing to resume with
                # yet. The checkpoint is already saved as of the last
                # completed step; just re-run to pick the same question
                # back up.
                print("\nInput closed before answering — progress so far is saved. Run again to continue from here.")
                return

            # Resume the graph
            result = await chat(answer, resume=True)

        report = result.get("deep_research_report") if isinstance(result, dict) else None
        if report:
            report_path = Path("research_report.md")
            report_path.write_text(report, encoding="utf-8")
            print(f"\nResearch report written to {report_path.resolve()}")

        execution_plan = result.get("execution_plan") if isinstance(result, dict) else None
        if execution_plan:
            print("\nExecution plan:", execution_plan.execution_summary)
            for group in execution_plan.execution_groups:
                print(f"  Group {group.group_id}: {', '.join(group.agents)}")

        if isinstance(result, dict):
            startup_name = result.get("startup_name")
            if startup_name:
                print(f"\nStartup Name: {startup_name}")

            for label, plan in (
                ("Business Plan", result.get("business_plan")),
                ("Product Plan", result.get("product_plan")),
                ("Engineering Plan", result.get("engineering_plan")),
                ("Finance Plan", result.get("finance_plan")),
                ("Growth Plan", result.get("growth_plan")),
                ("Investor Plan", result.get("investor_plan")),
                ("UI Plan", result.get("ui_plan")),
            ):
                if plan is not None:
                    print(f"\n{label}: {plan.summary}")

            rendered_pages = result.get("rendered_pages")
            if rendered_pages:
                out_dir = Path("ui_pages")
                out_dir.mkdir(exist_ok=True)
                for page in rendered_pages:
                    (out_dir / page.filename).write_text(page.html, encoding="utf-8")
                print(f"\nGenerated {len(rendered_pages)} HTML page(s) written to {out_dir.resolve()}")

            quality_decision = result.get("quality_decision")
            if quality_decision is not None:
                print(f"\nQuality Decision: {quality_decision.verdict} (overall {quality_decision.overall_score}/5)")
                if quality_decision.failed_team:
                    print(f"  Most responsible team: {quality_decision.failed_team}")
                print(f"  {quality_decision.summary}")

            print("\n--- Cost ---")
            for label, cost in (
                ("Business Manager", result.get("business_cost")),
                ("Product Manager", result.get("product_cost")),
                ("Engineering Team", result.get("engineering_cost")),
                ("Finance Team", result.get("finance_cost")),
                ("Growth Manager", result.get("growth_cost")),
                ("Investor Manager", result.get("investor_cost")),
            ):
                if cost is not None:
                    print(f"{label}: {cost.summary}")

            summary = global_summary()
            print(f"\nTotal (all models, this run): {summary.summary}")
            for model_cost in summary.by_model:
                flag = " [UNPRICED]" if model_cost.unpriced_requests else ""
                print(f"  {model_cost.model}: {model_cost.requests} req, ${model_cost.cost_usd:.4f}{flag}")

            log_path = Path("cost_log.json")
            export_global_log(log_path)
            print(f"\nFull per-call cost log written to {log_path.resolve()}")
    finally:
        # aiosqlite's background connection thread is not a daemon thread —
        # without an explicit close, the process hangs after finishing
        # instead of returning control to the shell. Confirmed live.
        await memory.conn.close()


if __name__ == "__main__":
    asyncio.run(run())
