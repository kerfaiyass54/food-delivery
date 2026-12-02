"""Environment-driven Kafka transport security.

Development defaults to PLAINTEXT for local brokers. Production must explicitly
configure KAFKA_SECURITY_PROTOCOL=SASL_SSL (or SSL with mutual TLS).
"""
import os
import ssl


def kafka_security_options() -> dict:
    environment = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "development").lower()
    protocol = os.getenv("KAFKA_SECURITY_PROTOCOL")
    if not protocol:
        if environment == "production":
            raise RuntimeError("KAFKA_SECURITY_PROTOCOL is required in production.")
        protocol = "PLAINTEXT"

    protocol = protocol.upper()
    if environment == "production" and protocol not in {"SASL_SSL", "SSL"}:
        raise RuntimeError("Production Kafka connections must use TLS (SASL_SSL or SSL).")
    options = {"security_protocol": protocol}
    if protocol.startswith("SASL"):
        mechanism = os.getenv("KAFKA_SASL_MECHANISM")
        username = os.getenv("KAFKA_SASL_USERNAME")
        password = os.getenv("KAFKA_SASL_PASSWORD")
        if not mechanism or not username or not password:
            raise RuntimeError("Kafka SASL mechanism, username and password are required.")
        options.update(
            sasl_mechanism=mechanism,
            sasl_plain_username=username,
            sasl_plain_password=password,
        )

    if protocol in {"SSL", "SASL_SSL"}:
        ca_file = os.getenv("KAFKA_SSL_CA_FILE")
        context = ssl.create_default_context(cafile=ca_file) if ca_file else ssl.create_default_context()
        options["ssl_context"] = context

    return options
