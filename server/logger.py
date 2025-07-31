#logger.py

import logging


def setup_logger(name="MedicalAssistant"):
    logg = logging.getLogger(name)
    logg.setLevel(logging.DEBUG)

    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)

    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] "
                                  "--- [%(message)s]")
    ch.setFormatter(formatter)

    if not logg.hasHandlers():
        logg.addHandler(ch)

    return logg

logger = setup_logger()

logger.info("RAG process started")
logger.debug("Debugging")
logger.error("Failed to load")
logger.critical("Critical message")
