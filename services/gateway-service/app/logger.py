import logging

def get_logger(service_name: str):
    logger = logging.getLogger(service_name)
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        '{"timestamp":"%(asctime)s","service":"' + service_name + '","level":"%(levelname)s","message":"%(message)s"}'
    )

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)

    if not logger.handlers:
        logger.addHandler(handler)

    return logger
