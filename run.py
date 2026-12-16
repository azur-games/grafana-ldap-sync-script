from script.core import startUserSync
from datetime import datetime, timezone
import argparse
import json
import logging
import sys


class JsonFormatter(logging.Formatter):
    """
    One JSON object per line (ts/level/logger/module/msg, stack trace in exc_info), so the cluster log pipeline takes the
    level from the record.
    """
    def __init__(self, msg_prefix=""):
        super().__init__()
        self._msg_prefix = msg_prefix

    def format(self, record):
        entry = {
            "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "msg": self._msg_prefix + record.getMessage(),
        }
        if record.exc_info:
            entry["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)

class DispatchingFormatter:
    def __init__(self, formatters, default_formatter):
        self._formatters = formatters
        self._default_formatter = default_formatter

    def format(self, record):
        formatter = self._formatters.get(record.name, self._default_formatter)
        return formatter.format(record)

def setup_logger():
    """
    Setting up the used logger. The 'mutate' logger will print whether dry-run is used and changes are being applied.
    """
    logger = logging.getLogger()
    while logger.handlers:
            logger.handlers.pop()

    formatter = DispatchingFormatter({
            'mutate': JsonFormatter('[SKIPPED] ' if args.dry_run else ''),
        },
        JsonFormatter()
    )
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Process config path')
    parser.add_argument('--config', dest='config_path', help='Path to the config_mock.yml file', required=True)
    parser.add_argument('--bind', dest='bind', help='Path to the binding file', required=True)
    parser.add_argument('--dry-run', dest='dry_run', default=False, help='If this flag is set, the script does not '
                                                                         'apply changes to grafana. The would-be '
                                                                         'changes are printed to the console.',
                        action='store_true')
    args = parser.parse_args()

    # setup the logger
    setup_logger()

    # starts the sync process
    if not startUserSync(args.config_path, args.bind, args.dry_run):
        sys.exit(1)
