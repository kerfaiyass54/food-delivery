using FoodDelivery.Api.Data;
using FoodDelivery.Api.Data.Candidatures;
using FoodDelivery.Api.Data.Chefs;
using FoodDelivery.Api.Data.Restaurants;
using FoodDelivery.Api.Services;
using FoodDelivery.Api.Services.AgentKafkaBridge;
using FoodDelivery.Api.Services.AgentKafkaBridge.Handlers;
using FoodDelivery.Api.Services.AgentKafkaBridge.Kafka;
using FoodDelivery.Api.Services.EventRecommendations;
using Confluent.Kafka;
using Microsoft.EntityFrameworkCore;
using FoodDelivery.Api.Security;

var builder = WebApplication.CreateBuilder(args);

var connectionString = builder.Configuration.GetConnectionString("FoodDelivery");
if (string.IsNullOrWhiteSpace(connectionString))
{
    throw new InvalidOperationException(
        "Database connection string is missing. Set ConnectionStrings__FoodDelivery or user secrets.");
}

builder.Services.AddKeycloakAuthentication(builder.Configuration, builder.Environment);
builder.Services.AddHttpContextAccessor();
builder.Services.AddStackExchangeRedisCache(options =>
{
    options.Configuration = builder.Configuration["Redis:Configuration"] ?? "localhost:6379";
    options.InstanceName = "FoodDelivery:";
});

builder.Services.AddControllers().AddJsonOptions(options =>
{
    options.JsonSerializerOptions.Converters.Add(new FoodDelivery.Api.Infrastructure.Json.DateOnlyJsonConverter());
    options.JsonSerializerOptions.Converters.Add(new FoodDelivery.Api.Infrastructure.Json.TimeOnlyJsonConverter());
});
builder.Services.AddSingleton<IProducer<Null, string>>(_ =>
{
    var config = new ProducerConfig
    {
        BootstrapServers = builder.Configuration["Kafka:BootstrapServers"] ?? "localhost:9092",
        ClientId = "food-delivery-agent-bridge-producer"
    };
    config.ApplyKafkaSecurity(builder.Configuration, builder.Environment);
    return new ProducerBuilder<Null, string>(config).Build();
});
builder.Services.AddSingleton<IProducer<string, string>>(_ =>
{
    var config = new ProducerConfig
    {
        BootstrapServers = builder.Configuration["Kafka:BootstrapServers"] ?? "localhost:9092",
        ClientId = "food-delivery-event-recommendations-producer"
    };
    config.ApplyKafkaSecurity(builder.Configuration, builder.Environment);
    return new ProducerBuilder<string, string>(config).Build();
});
builder.Services.AddHttpClient("EventRecommendation", client =>
{
    client.Timeout = TimeSpan.FromSeconds(10);
});
builder.Services.AddScoped<IEventRecommendationService, EventRecommendationService>();
builder.Services.AddSingleton<IAgentResponsePublisher, KafkaAgentResponsePublisher>();
builder.Services.AddSingleton<AgentRequestDispatcher>();
builder.Services.AddScoped<IMenuLookupHandler, MenuLookupHandler>();
builder.Services.AddScoped<IClientBudgetHandler, ClientBudgetHandler>();
builder.Services.AddHostedService<AgentKafkaBridgeService>();
builder.Services.AddDbContext<FoodDeliveryDbContext>(options => options.UseNpgsql(connectionString));
builder.Services.AddCors(options =>
{
    options.AddPolicy("FoodDeliveryUi", policy =>
    {
        var allowedOrigins = builder.Configuration.GetSection("Cors:AllowedOrigins").Get<string[]>();
        if (allowedOrigins is { Length: > 0 })
        {
            policy.WithOrigins(allowedOrigins).AllowAnyHeader().AllowAnyMethod();
        }
        else
        {
            policy.WithOrigins("http://localhost:4200", "https://localhost:4200")
                .AllowAnyHeader()
                .AllowAnyMethod();
        }
    });
});
builder.Services.AddScoped<IRestaurantRepository, RestaurantRepository>();
builder.Services.AddScoped<IChefRepository, ChefRepository>();
builder.Services.AddScoped<ICandidatureRepository, CandidatureRepository>();
builder.Services.AddScoped<IRestaurantService, RestaurantService>();
builder.Services.AddScoped<IChefService, ChefService>();
builder.Services.AddScoped<ICandidatureService, CandidatureService>();
builder.Services.AddScoped<IChefProfileService, ChefProfileService>();
builder.Services.AddScoped<IChefCandidatureService, ChefCandidatureService>();
builder.Services.AddScoped<IRestaurantSearchService, RestaurantSearchService>();
builder.Services.AddScoped<IOwnerService, OwnerService>();
builder.Services.AddScoped<IClientService, ClientService>();
builder.Services.AddScoped<IProductService, ProductService>();
builder.Services.AddScoped<IPurchaseService, PurchaseService>();
builder.Services.AddScoped<IOrderService, OrderService>();
builder.Services.AddScoped<IOwnerOrderService, OwnerOrderService>();
builder.Services.AddScoped<IDeliveryManSearchService, DeliveryManSearchService>();
builder.Services.AddScoped<IOwnerDeliveryService, OwnerDeliveryService>();
builder.Services.AddScoped<IDeliveryManCommandService, DeliveryManCommandService>();
// Learn more about configuring Swagger/OpenAPI at https://aka.ms/aspnetcore/swashbuckle
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var app = builder.Build();

// Configure the HTTP request pipeline.
if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.UseHttpsRedirection();

app.UseCors("FoodDeliveryUi");
app.UseAuthentication();
app.UseAuthorization();

app.MapControllers();

// Log database connection failures with application context without exposing credentials.
app.Logger.LogInformation("FoodDelivery API starting with PostgreSQL-backed restaurant services");

app.Run();
