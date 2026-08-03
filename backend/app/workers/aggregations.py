from __future__ import annotations

from celery import shared_task


@shared_task(name="app.workers.aggregations.refresh_aggregates")
def refresh_aggregates():
    """
    MVP stub.
    PRD: refresh dashboard aggregated metrics every 15 minutes.
    Implement materialized views or rollup tables in sprint 2.
    """
    return {"ok": True}

