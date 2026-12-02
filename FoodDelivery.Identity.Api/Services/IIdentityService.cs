using FoodDelivery.Identity.Api.Contracts;
namespace FoodDelivery.Identity.Api.Services;
public interface IIdentityService {
 Task<UserResponse> CreateAsync(CreateUserRequest r,CancellationToken ct);Task<UserResponse> GetAsync(string id,CancellationToken ct);
 Task<UserResponse> UpdateAsync(string id,UpdateUserRequest r,CancellationToken ct);Task DeleteAsync(string id,CancellationToken ct);
 Task<UserResponse> RolesAsync(string id,IReadOnlyCollection<string> roles,CancellationToken ct);Task PasswordAsync(string id,ChangePasswordRequest r,CancellationToken ct);
 Task<IReadOnlyCollection<SessionResponse>> SessionsAsync(string id,CancellationToken ct);Task CloseSessionAsync(string id,string sessionId,CancellationToken ct);Task CloseAllAsync(string id,CancellationToken ct);
}