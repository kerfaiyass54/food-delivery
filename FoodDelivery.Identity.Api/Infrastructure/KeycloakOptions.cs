namespace FoodDelivery.Identity.Api.Infrastructure;
public sealed class KeycloakOptions {
 public string BaseUrl {get;set;}="http://localhost:8080"; public string Realm {get;set;}="food-delivery";
 public string TokenRealm {get;set;}="master"; public string ClientId {get;set;}=""; public string ClientSecret {get;set;}="";
}