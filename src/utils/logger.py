import logging
import sys
import os
import watchtower  
from .aws_clients import get_boto3_session

LOG_GROUP_NAME = os.environ.get("CLOUDWATCH_LOG_GROUP", "ChatBotJuridico-Logs")

def setup_logger():
    logger_instance = logging.getLogger("chatbot_juridico")
    if logger_instance.hasHandlers():
        return logger_instance

    logger_instance.setLevel(logging.INFO)
    log_format = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(log_format)
    logger_instance.addHandler(stream_handler)

    try:
        session = get_boto3_session()
        cloudwatch_client = session.client("logs")

        cloudwatch_handler = watchtower.CloudWatchLogHandler(
            boto3_client=cloudwatch_client,
            log_group_name=LOG_GROUP_NAME,
            create_log_group=True,
            use_queues=False
        )
        cloudwatch_handler.setFormatter(log_format)
        logger_instance.addHandler(cloudwatch_handler)
        logger_instance.info(f"Logger configurado para enviar logs ao CloudWatch, grupo: '{LOG_GROUP_NAME}'.")
    except Exception as e:
        logger_instance.error(f"Falha ao configurar o handler do CloudWatch: {e}")
        logger_instance.warning("Os logs serão enviados apenas para o console.")

    return logger_instance

log = setup_logger()
