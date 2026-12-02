using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.IdentityModel.Tokens;
using System.Security.Claims;
using System.Text.Json;

namespace FoodDelivery.Api.Security;

public static class KeycloakAuthenticationExtensions
{
 public static IServiceCollection AddKeycloakAuthentication(this IServiceCollection services,IConfiguration configuration,IHostEnvironment environment)
 {
  var section=configuration.GetSection("Authentication:Keycloak");
  var authority=section["Authority"]??throw new InvalidOperationException("Authentication:Keycloak:Authority is required.");
  var audience=section["Audience"]??throw new InvalidOperationException("Authentication:Keycloak:Audience is required.");
  var requireHttpsMetadata=section.GetValue("RequireHttpsMetadata",true);
  if(!environment.IsDevelopment() && (!requireHttpsMetadata || !Uri.TryCreate(authority,UriKind.Absolute,out var authorityUri) || authorityUri.Scheme!=Uri.UriSchemeHttps))
   throw new InvalidOperationException("Production Keycloak authority and metadata must use HTTPS.");
  services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme).AddJwtBearer(options=>{
   options.Authority=authority.TrimEnd('/');options.RequireHttpsMetadata=requireHttpsMetadata;options.MapInboundClaims=false;
   options.TokenValidationParameters=new TokenValidationParameters{ValidateIssuer=true,ValidIssuer=authority.TrimEnd('/'),ValidateAudience=true,ValidAudience=audience,ValidateLifetime=true,RequireExpirationTime=true,RequireSignedTokens=true,ValidateIssuerSigningKey=true,ValidAlgorithms=new[] { SecurityAlgorithms.RsaSha256 },ClockSkew=TimeSpan.FromSeconds(60),NameClaimType="preferred_username",RoleClaimType="roles"};
   options.Events=new JwtBearerEvents{OnTokenValidated=context=>{
    var claim=context.Principal?.FindFirst("realm_access")?.Value;
    if(!string.IsNullOrWhiteSpace(claim)){try{using var doc=JsonDocument.Parse(claim);if(doc.RootElement.TryGetProperty("roles",out var roles)){var identity=context.Principal?.Identity as ClaimsIdentity;foreach(var role in roles.EnumerateArray())if(role.GetString() is {Length:>0} name)identity?.AddClaim(new Claim("roles",name));}}catch(JsonException){context.Fail("Invalid realm role claim.");}}
    return Task.CompletedTask;
   }};
  });
  services.AddAuthorization(o=>{
   o.FallbackPolicy=new Microsoft.AspNetCore.Authorization.AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build();
   o.AddPolicy("AdminOnly",p=>p.RequireRole("admin"));o.AddPolicy("OwnerOnly",p=>p.RequireRole("owner","admin"));o.AddPolicy("ChefOnly",p=>p.RequireRole("chef","admin"));o.AddPolicy("ClientOnly",p=>p.RequireRole("client","admin"));o.AddPolicy("DeliveryManOnly",p=>p.RequireRole("delivery-man","admin"));
  });
  return services;
 }
}