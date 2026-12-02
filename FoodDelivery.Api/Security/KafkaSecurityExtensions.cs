using Confluent.Kafka;

namespace FoodDelivery.Api.Security;

public static class KafkaSecurityExtensions
{
    public static void ApplyKafkaSecurity(
        this ClientConfig config,
        IConfiguration configuration,
        IHostEnvironment environment)
    {
        var protocolValue = configuration["Kafka:SecurityProtocol"];
        if (string.IsNullOrWhiteSpace(protocolValue))
        {
            if (environment.IsProduction())
                throw new InvalidOperationException("Kafka:SecurityProtocol must be configured in production.");
            config.SecurityProtocol = SecurityProtocol.Plaintext;
            return;
        }

        if (!Enum.TryParse<SecurityProtocol>(protocolValue, true, out var protocol))
            throw new InvalidOperationException("Kafka:SecurityProtocol is invalid.");

        if (environment.IsProduction() && protocol is not (SecurityProtocol.SaslSsl or SecurityProtocol.Ssl))
            throw new InvalidOperationException("Production Kafka connections must use TLS (SASL_SSL or SSL).");

        config.SecurityProtocol = protocol;
        if (protocol is SecurityProtocol.SaslSsl or SecurityProtocol.SaslPlaintext)
        {
            var mechanism = configuration["Kafka:SaslMechanism"];
            var username = configuration["Kafka:SaslUsername"];
            var password = configuration["Kafka:SaslPassword"];
            if (string.IsNullOrWhiteSpace(mechanism) ||
                string.IsNullOrWhiteSpace(username) ||
                string.IsNullOrWhiteSpace(password))
                throw new InvalidOperationException("Kafka SASL mechanism, username and password are required.");

            if (!Enum.TryParse<SaslMechanism>(mechanism, true, out var parsedMechanism))
                throw new InvalidOperationException("Kafka:SaslMechanism is invalid.");

            config.SaslMechanism = parsedMechanism;
            config.SaslUsername = username;
            config.SaslPassword = password;
        }

        config.SslCaLocation = configuration["Kafka:SslCaLocation"];
        config.SslCertificateLocation = configuration["Kafka:SslCertificateLocation"];
        config.SslKeyLocation = configuration["Kafka:SslKeyLocation"];
        config.SslKeyPassword = configuration["Kafka:SslKeyPassword"];
    }
}
