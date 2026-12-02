using FoodDelivery.Identity.Api.Data;
using FoodDelivery.Identity.Api.Infrastructure;
using FoodDelivery.Identity.Api.Services;
using Microsoft.EntityFrameworkCore;
var builder = WebApplication.CreateBuilder(args);
var cs = builder.Configuration.GetConnectionString("FoodDelivery") ?? throw new InvalidOperationException("ConnectionStrings:FoodDelivery is required.");
builder.Services.AddDbContext<IdentityDbContext>(o => o.UseNpgsql(cs));
builder.Services.Configure<KeycloakOptions>(builder.Configuration.GetSection("Keycloak"));
builder.Services.AddHttpClient<IKeycloakAdminClient, KeycloakAdminClient>();
builder.Services.AddScoped<IIdentityService, IdentityService>();
builder.Services.AddControllers(); builder.Services.AddEndpointsApiExplorer(); builder.Services.AddSwaggerGen();
var app = builder.Build();
if (app.Environment.IsDevelopment()) { app.UseSwagger(); app.UseSwaggerUI(); }
app.MapGet("/health", () => Results.Ok(new { status = "ok" }));
app.MapControllers(); app.Run();