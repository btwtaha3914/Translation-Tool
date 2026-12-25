"""
Translation Pro - Main Entry Point
"""
import logging
from pathlib import Path
import config
from gui.main_window import TranslationApp


def setup_logging():
    """Configure logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
        handlers=[
            logging.FileHandler(config.LOG_DIR / 'app.log'),
            logging.StreamHandler()
        ]
    )


def main():
    """Application entry point"""
    setup_logging()
    
    logger = logging.getLogger(__name__)
    logger.info(f"Starting {config.APP_NAME} v{config.APP_VERSION}")
    
    # Launch GUI
    app = TranslationApp()
    app.mainloop()


if __name__ == "__main__":
    main()