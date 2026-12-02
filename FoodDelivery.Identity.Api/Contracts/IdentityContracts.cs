namespace FoodDelivery.Identity.Api.Contracts;
public sealed record CreateUserRequest(string Username,string Email,string FirstName,string LastName,bool Enabled=true,string? TemporaryPassword=null,IReadOnlyCollection<string>? Roles=null,int? ClientId=null,int? OwnerId=null,int? ChefId=null,int? DeliveryManId=null,int? RestaurantId=null);
public sealed record UpdateUserRequest(string Email,string FirstName,string LastName,bool Enabled,int? ClientId=null,int? OwnerId=null,int? ChefId=null,int? DeliveryManId=null,int? RestaurantId=null);
public sealed record ChangePasswordRequest(string Password,bool Temporary=false);
public sealed record RolesRequest(IReadOnlyCollection<string> Roles);
public sealed record UserResponse(string Id,string Username,string Email,string FirstName,string LastName,bool Enabled,IReadOnlyCollection<string> Roles,string SyncStatus);
public sealed record SessionResponse(string SessionId,string UserId,string Username,DateTimeOffset StartedAt,DateTimeOffset? LastSeenAt,DateTimeOffset? ClosedAt,string Status,string? IpAddress,string? CloseReason);
