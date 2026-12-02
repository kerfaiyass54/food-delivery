using System.Net.Http.Headers;
using System.Net.Http.Json;
using Microsoft.Extensions.Options;
namespace FoodDelivery.Identity.Api.Infrastructure;
public sealed class KeycloakAdminClient : IKeycloakAdminClient {
 readonly HttpClient http; readonly KeycloakOptions opt;
 public KeycloakAdminClient(HttpClient h,IOptions<KeycloakOptions> o,IHostEnvironment environment){http=h;opt=o.Value;var baseUri=new Uri(opt.BaseUrl.TrimEnd('/')+"/");if(!environment.IsDevelopment()&&baseUri.Scheme!=Uri.UriSchemeHttps)throw new InvalidOperationException("Keycloak Admin API must use HTTPS outside development.");http.BaseAddress=baseUri;}
 async Task<string> Auth(CancellationToken ct){
  using var form=new FormUrlEncodedContent(new Dictionary<string,string>{{"grant_type","client_credentials"},{"client_id",opt.ClientId},{"client_secret",opt.ClientSecret}});
  using var res=await http.PostAsync($"realms/{opt.TokenRealm}/protocol/openid-connect/token",form,ct);res.EnsureSuccessStatusCode();
  var token=await res.Content.ReadFromJsonAsync<Token>(cancellationToken:ct)??throw new InvalidOperationException("Empty Keycloak token response.");
  return token.access_token;
 }
 async Task<HttpResponseMessage> Send(HttpMethod method,string path,HttpContent? body,CancellationToken ct){
  var accessToken=await Auth(ct); var req=new HttpRequestMessage(method,path){Content=body}; req.Headers.Authorization=new AuthenticationHeaderValue("Bearer",accessToken); return await http.SendAsync(req,ct);
 }
 string Realm=>$"admin/realms/{Uri.EscapeDataString(opt.Realm)}";
 public async Task<string> CreateUserAsync(KcUser u,CancellationToken ct){
  var body=new{username=u.Username,email=u.Email,firstName=u.FirstName,lastName=u.LastName,enabled=u.Enabled,attributes=u.Attributes};
  using var r=await Send(HttpMethod.Post,$"{Realm}/users",JsonContent.Create(body),ct);r.EnsureSuccessStatusCode();
  var id=r.Headers.Location?.ToString().TrimEnd('/').Split('/').Last();return string.IsNullOrWhiteSpace(id)?throw new InvalidOperationException("Keycloak did not return created user id."):id;
 }
 public async Task<KcUser> GetUserAsync(string id,CancellationToken ct){
  using var r=await Send(HttpMethod.Get,$"{Realm}/users/{Uri.EscapeDataString(id)}",null,ct);r.EnsureSuccessStatusCode();
  var u=await r.Content.ReadFromJsonAsync<UserDto>(cancellationToken:ct)??throw new InvalidOperationException("Empty user response.");return new(u.id,u.username,u.email??"",u.firstName??"",u.lastName??"",u.enabled,u.attributes);
 }
 public async Task UpdateUserAsync(KcUser u,CancellationToken ct){
  using var r=await Send(HttpMethod.Put,$"{Realm}/users/{Uri.EscapeDataString(u.Id)}",JsonContent.Create(new{username=u.Username,email=u.Email,firstName=u.FirstName,lastName=u.LastName,enabled=u.Enabled,attributes=u.Attributes}),ct);r.EnsureSuccessStatusCode();
 }
 public async Task DeleteUserAsync(string id,CancellationToken ct){using var r=await Send(HttpMethod.Delete,$"{Realm}/users/{Uri.EscapeDataString(id)}",null,ct);r.EnsureSuccessStatusCode();}
 public async Task<IReadOnlyList<string>> GetRolesAsync(string id,CancellationToken ct){
  using var r=await Send(HttpMethod.Get,$"{Realm}/users/{Uri.EscapeDataString(id)}/role-mappings/realm",null,ct);r.EnsureSuccessStatusCode();
  return (await r.Content.ReadFromJsonAsync<List<Role>>(cancellationToken:ct)??new()).Select(x=>x.name).ToArray();
 }
 public async Task SetRolesAsync(string id,IReadOnlyCollection<string> names,CancellationToken ct){
  using var allRes=await Send(HttpMethod.Get,$"{Realm}/roles",null,ct);allRes.EnsureSuccessStatusCode();var all=await allRes.Content.ReadFromJsonAsync<List<Role>>(cancellationToken:ct)??new();
  var chosen=all.Where(x=>names.Contains(x.name,StringComparer.OrdinalIgnoreCase)).ToList();
  var missing=names.Except(chosen.Select(x=>x.name),StringComparer.OrdinalIgnoreCase).ToArray();if(missing.Length>0)throw new ArgumentException("Unknown roles: "+string.Join(", ",missing));
  using var curRes=await Send(HttpMethod.Get,$"{Realm}/users/{Uri.EscapeDataString(id)}/role-mappings/realm",null,ct);curRes.EnsureSuccessStatusCode();var current=await curRes.Content.ReadFromJsonAsync<List<Role>>(cancellationToken:ct)??new();
  var remove=current.Where(x=>!names.Contains(x.name,StringComparer.OrdinalIgnoreCase)).ToList();var add=chosen.Where(x=>current.All(c=>c.id!=x.id)).ToList();
  if(remove.Count>0){using var d=await Send(HttpMethod.Delete,$"{Realm}/users/{id}/role-mappings/realm",JsonContent.Create(remove),ct);d.EnsureSuccessStatusCode();}
  if(add.Count>0){using var a=await Send(HttpMethod.Post,$"{Realm}/users/{id}/role-mappings/realm",JsonContent.Create(add),ct);a.EnsureSuccessStatusCode();}
 }
 public async Task SetPasswordAsync(string id,string password,bool temporary,CancellationToken ct){
  using var r=await Send(HttpMethod.Put,$"{Realm}/users/{id}/reset-password",JsonContent.Create(new{type="password",value=password,temporary}),ct);r.EnsureSuccessStatusCode();
 }
 public async Task<IReadOnlyList<KcSession>> GetSessionsAsync(string id,CancellationToken ct){
  using var r=await Send(HttpMethod.Get,$"{Realm}/users/{id}/sessions",null,ct);r.EnsureSuccessStatusCode();
  return (await r.Content.ReadFromJsonAsync<List<SessionDto>>(cancellationToken:ct)??new()).Select(s=>new KcSession(s.id,s.userId,s.username,s.ipAddress,s.start,s.lastAccess)).ToArray();
 }
 public async Task LogoutAllAsync(string id,CancellationToken ct){using var r=await Send(HttpMethod.Post,$"{Realm}/users/{id}/logout",null,ct);r.EnsureSuccessStatusCode();}
 public Task LogoutSessionAsync(string userId,string sessionId,CancellationToken ct)=>throw new NotSupportedException("Keycloak standard Admin REST API does not expose a portable per-session logout operation; use a session-owning client revocation flow.");
 sealed class Token{public string access_token{get;set;}="";} sealed class UserDto{public string id{get;set;}="";public string username{get;set;}="";public string? email{get;set;}public string? firstName{get;set;}public string? lastName{get;set;}public bool enabled{get;set;}public Dictionary<string,string[]>? attributes{get;set;}}
 sealed class Role{public string id{get;set;}="";public string name{get;set;}="";} sealed class SessionDto{public string id{get;set;}="";public string userId{get;set;}="";public string username{get;set;}="";public string? ipAddress{get;set;}public long start{get;set;}public long lastAccess{get;set;}}
}