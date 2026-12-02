namespace FoodDelivery.Identity.Api.Infrastructure;
public sealed record KcUser(string Id,string Username,string Email,string FirstName,string LastName,bool Enabled,Dictionary<string,string[]>? Attributes=null);
public sealed record KcSession(string Id,string UserId,string Username,string? IpAddress,long Start,long LastAccess);
public interface IKeycloakAdminClient {
 Task<string> CreateUserAsync(KcUser user,CancellationToken ct); Task<KcUser> GetUserAsync(string id,CancellationToken ct);
 Task UpdateUserAsync(KcUser user,CancellationToken ct); Task DeleteUserAsync(string id,CancellationToken ct);
 Task<IReadOnlyList<string>> GetRolesAsync(string id,CancellationToken ct); Task SetRolesAsync(string id,IReadOnlyCollection<string> roles,CancellationToken ct);
 Task SetPasswordAsync(string id,string password,bool temporary,CancellationToken ct);
 Task<IReadOnlyList<KcSession>> GetSessionsAsync(string id,CancellationToken ct); Task LogoutAllAsync(string id,CancellationToken ct);
 Task LogoutSessionAsync(string userId,string sessionId,CancellationToken ct);
}