using System.Text.Json;
using FoodDelivery.Identity.Api.Contracts;
using FoodDelivery.Identity.Api.Data;
using FoodDelivery.Identity.Api.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Identity.Api.Services;

public sealed class IdentityService : IIdentityService
{
    private readonly IdentityDbContext db;
    private readonly IKeycloakAdminClient keycloak;
    public IdentityService(IdentityDbContext db, IKeycloakAdminClient keycloak) { this.db = db; this.keycloak = keycloak; }

    public async Task<UserResponse> CreateAsync(CreateUserRequest r, CancellationToken ct)
    {
        await EnsureDatabaseAsync(ct);
        ValidateRoleBindings(r.Roles ?? Array.Empty<string>(), r.ClientId, r.OwnerId, r.ChefId, r.DeliveryManId);
        var id = await keycloak.CreateUserAsync(new KcUser("", r.Username, r.Email, r.FirstName, r.LastName, r.Enabled, BuildAttributes(r.ClientId, r.OwnerId, r.ChefId, r.DeliveryManId, r.RestaurantId)), ct);
        try {
            if (!string.IsNullOrWhiteSpace(r.TemporaryPassword)) await keycloak.SetPasswordAsync(id, r.TemporaryPassword, true, ct);
            if (r.Roles?.Count > 0) await keycloak.SetRolesAsync(id, r.Roles, ct);
            var roles = await keycloak.GetRolesAsync(id, ct);
            var row = new IdentityUser { KeycloakId=id, Username=r.Username, Email=r.Email, FirstName=r.FirstName, LastName=r.LastName, Enabled=r.Enabled, RolesJson=JsonSerializer.Serialize(roles) };
            db.Users.Add(row); await db.SaveChangesAsync(ct); return Map(row);
        } catch { await keycloak.DeleteUserAsync(id, ct); throw; }
    }

    public async Task<UserResponse> GetAsync(string id, CancellationToken ct)
    {
        var user = await keycloak.GetUserAsync(id, ct);
        var roles = await keycloak.GetRolesAsync(id, ct);
        var row = await db.Users.SingleOrDefaultAsync(x=>x.KeycloakId==id,ct) ?? new IdentityUser { KeycloakId=id };
        Copy(user,roles,row);
        if (db.Entry(row).State==EntityState.Detached) db.Users.Add(row);
        row.SyncStatus="Synced"; row.UpdatedAt=DateTimeOffset.UtcNow; await db.SaveChangesAsync(ct); return Map(row);
    }

    public async Task<UserResponse> UpdateAsync(string id, UpdateUserRequest r, CancellationToken ct)
    {
        await EnsureDatabaseAsync(ct);
        var old = await keycloak.GetUserAsync(id,ct);
        var roles = await keycloak.GetRolesAsync(id, ct);
        var attributes = r.ClientId is null && r.OwnerId is null && r.ChefId is null && r.DeliveryManId is null && r.RestaurantId is null
            ? old.Attributes
            : BuildAttributes(r.ClientId, r.OwnerId, r.ChefId, r.DeliveryManId, r.RestaurantId);
        ValidateRoleBindings(roles, r.ClientId ?? ReadAttribute(old.Attributes, "client_id"),
            r.OwnerId ?? ReadAttribute(old.Attributes, "owner_id"), r.ChefId ?? ReadAttribute(old.Attributes, "chef_id"),
            r.DeliveryManId ?? ReadAttribute(old.Attributes, "delivery_man_id"));
        var updated = old with { Email=r.Email, FirstName=r.FirstName, LastName=r.LastName, Enabled=r.Enabled, Attributes=attributes };
        await keycloak.UpdateUserAsync(updated,ct);
        try {
            var roles=await keycloak.GetRolesAsync(id,ct);
            var row=await db.Users.SingleOrDefaultAsync(x=>x.KeycloakId==id,ct) ?? new IdentityUser { KeycloakId=id };
            Copy(updated,roles,row); row.SyncStatus="Synced"; row.UpdatedAt=DateTimeOffset.UtcNow;
            if(db.Entry(row).State==EntityState.Detached) db.Users.Add(row);
            await db.SaveChangesAsync(ct); return Map(row);
        } catch {
            await keycloak.UpdateUserAsync(old,ct);
            throw;
        }
    }

    public async Task DeleteAsync(string id,CancellationToken ct)
    {
        await EnsureDatabaseAsync(ct);
        await keycloak.DeleteUserAsync(id,ct);
        var row=await db.Users.SingleOrDefaultAsync(x=>x.KeycloakId==id,ct); if(row!=null) db.Users.Remove(row);
        var sessions=await db.Sessions.Where(x=>x.KeycloakUserId==id && x.Status=="Active").ToListAsync(ct);
        foreach(var s in sessions){s.Status="Closed";s.ClosedAt=DateTimeOffset.UtcNow;s.CloseReason="UserDeleted";}
        await db.SaveChangesAsync(ct);
    }

    public async Task<UserResponse> RolesAsync(string id,IReadOnlyCollection<string> roles,CancellationToken ct)
    {
        var user = await keycloak.GetUserAsync(id, ct);
        ValidateRoleBindings(roles, ReadAttribute(user.Attributes, "client_id"), ReadAttribute(user.Attributes, "owner_id"),
            ReadAttribute(user.Attributes, "chef_id"), ReadAttribute(user.Attributes, "delivery_man_id"));
        await keycloak.SetRolesAsync(id,roles,ct);
        return await GetAsync(id,ct);
    }

    public Task PasswordAsync(string id,ChangePasswordRequest r,CancellationToken ct)
    { if(string.IsNullOrWhiteSpace(r.Password)) throw new ArgumentException("Password is required."); return keycloak.SetPasswordAsync(id,r.Password,r.Temporary,ct); }

    public async Task<IReadOnlyCollection<SessionResponse>> SessionsAsync(string id,CancellationToken ct)
    {
        await EnsureDatabaseAsync(ct);
        var remote=await keycloak.GetSessionsAsync(id,ct);
        var rows=await db.Sessions.Where(x=>x.KeycloakUserId==id).ToListAsync(ct);
        var remoteIds=remote.Select(x=>x.Id).ToHashSet(StringComparer.Ordinal);
        var now=DateTimeOffset.UtcNow;
        foreach(var row in rows.Where(x=>x.Status=="Active"&&!remoteIds.Contains(x.KeycloakSessionId)))
        {row.Status="Closed";row.ClosedAt=now;row.CloseReason ??="SessionEndedInKeycloak";}
        foreach(var s in remote)
        {
            var row=rows.SingleOrDefault(x=>x.KeycloakSessionId==s.Id);
            if(row==null){row=new IdentitySession{KeycloakSessionId=s.Id,KeycloakUserId=id,Username=s.Username};db.Sessions.Add(row);rows.Add(row);}
            row.Username=s.Username;row.StartedAt=DateTimeOffset.FromUnixTimeMilliseconds(s.Start);
            row.LastSeenAt=DateTimeOffset.FromUnixTimeMilliseconds(s.LastAccess);row.IpAddress=s.IpAddress;
            row.Status="Active";row.ClosedAt=null;row.LastSynchronizedAt=now;
        }
        await db.SaveChangesAsync(ct);
        return rows.OrderByDescending(x=>x.StartedAt).Select(Map).ToArray();
    }

    public async Task CloseSessionAsync(string id,string sessionId,CancellationToken ct)
    {
        await EnsureDatabaseAsync(ct);
        await keycloak.LogoutSessionAsync(id,sessionId,ct);
        var row=await db.Sessions.SingleOrDefaultAsync(x=>x.KeycloakUserId==id&&x.KeycloakSessionId==sessionId,ct);
        if(row!=null){row.Status="Closed";row.ClosedAt=DateTimeOffset.UtcNow;row.CloseReason="AdminClosedSession";await db.SaveChangesAsync(ct);}
    }

    public async Task CloseAllAsync(string id,CancellationToken ct)
    {
        await EnsureDatabaseAsync(ct);
        await keycloak.LogoutAllAsync(id,ct);
        var rows=await db.Sessions.Where(x=>x.KeycloakUserId==id&&x.Status=="Active").ToListAsync(ct);
        foreach(var row in rows){row.Status="Closed";row.ClosedAt=DateTimeOffset.UtcNow;row.CloseReason="AdminLogoutAll";}
        await db.SaveChangesAsync(ct);
    }

    private static int? ReadAttribute(Dictionary<string,string[]>? attributes, string name)
    {
        if (attributes is null || !attributes.TryGetValue(name, out var values) || values.Length == 0)
            return null;
        return int.TryParse(values[0], out var value) ? value : null;
    }

    private static void ValidateRoleBindings(IReadOnlyCollection<string> roles, int? clientId, int? ownerId, int? chefId, int? deliveryManId)
    {
        var normalized = roles.ToHashSet(StringComparer.OrdinalIgnoreCase);
        if (normalized.Contains("client") && clientId is not > 0) throw new ArgumentException("A client role requires a valid ClientId.");
        if (normalized.Contains("owner") && ownerId is not > 0) throw new ArgumentException("An owner role requires a valid OwnerId.");
        if (normalized.Contains("chef") && chefId is not > 0) throw new ArgumentException("A chef role requires a valid ChefId.");
        if (normalized.Contains("delivery-man") && deliveryManId is not > 0) throw new ArgumentException("A delivery-man role requires a valid DeliveryManId.");
    }

    private static Dictionary<string,string[]> BuildAttributes(int? clientId,int? ownerId,int? chefId,int? deliveryManId,int? restaurantId)
    {
        var attributes = new Dictionary<string,string[]>(StringComparer.Ordinal);
        Add("client_id", clientId); Add("owner_id", ownerId); Add("chef_id", chefId);
        Add("delivery_man_id", deliveryManId); Add("restaurant_id", restaurantId);
        return attributes;
        void Add(string name,int? value) { if (value is > 0) attributes[name] = new[] { value.Value.ToString(System.Globalization.CultureInfo.InvariantCulture) }; }
    }

    private async Task EnsureDatabaseAsync(CancellationToken ct)
    { if(!await db.Database.CanConnectAsync(ct)) throw new InvalidOperationException("PostgreSQL is unavailable."); }
    private static void Copy(KcUser u,IReadOnlyList<string> roles,IdentityUser row)
    { row.Username=u.Username;row.Email=u.Email;row.FirstName=u.FirstName;row.LastName=u.LastName;row.Enabled=u.Enabled;row.RolesJson=JsonSerializer.Serialize(roles); }
    private static UserResponse Map(IdentityUser x)=>new(x.KeycloakId,x.Username,x.Email,x.FirstName,x.LastName,x.Enabled,JsonSerializer.Deserialize<string[]>(x.RolesJson)??Array.Empty<string>(),x.SyncStatus);
    private static SessionResponse Map(IdentitySession x)=>new(x.KeycloakSessionId,x.KeycloakUserId,x.Username,x.StartedAt,x.LastSeenAt,x.ClosedAt,x.Status,x.IpAddress,x.CloseReason);
}