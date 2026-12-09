"""Scheduled jobs. Run them with a scheduler (cron, or the cron jobs of your host):

    # each night at 02:00: make questions for notes that changed
    0 2 * * *  cd /path/to/wa_learning_assistant && .venv/bin/python -m scripts.jobs nightly
    # each hour: send the daily review reminder to users whose morning it is
    0 * * * *  cd /path/to/wa_learning_assistant && .venv/bin/python -m scripts.jobs reminders

Both jobs are safe to run again: a note is not done twice, and a user gets one reminder a day.
"""
from __future__ import annotations

import argparse
import logging

from app.config import load_settings
from app.container import build_container
from app.services import questions, whatsapp

log = logging.getLogger("jobs")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("job", choices=["nightly", "reminders"])
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    c = build_container(load_settings())
    with c.unit_of_work() as uow:
        if args.job == "nightly":
            questions.run_nightly(uow, c.question_maker)
        else:
            sent = questions.send_review_reminders(uow, c.notifier)
            log.info("Review reminders sent to %s users", sent)
            sent = whatsapp.send_reminders(uow, c.whatsapp)
            log.info("WhatsApp review reminders sent to %s numbers", sent)


if __name__ == "__main__":
    main()
