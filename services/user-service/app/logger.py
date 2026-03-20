import logging
import sys

def get_logger(service_name: str):
    # Create logger
    logger = logging.getLogger(service_name)
    logger.setLevel(logging.INFO)

    # Create formatter: Time | Level | Message
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Create console handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # Avoid duplicate logs if get_logger is called twice
    if not logger.handlers:
        logger.addHandler(handler)
    
    # Prevent logs from propagating to the root logger (duplicates)
    logger.propagate = False

    return logger