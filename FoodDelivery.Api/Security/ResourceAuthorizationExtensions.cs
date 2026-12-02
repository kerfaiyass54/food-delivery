using System.Security.Claims;
using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Security;

public static class ResourceAuthorizationExtensions
{
    /// <summary>
    /// Checks record ownership using an immutable, signed Keycloak access-token claim.
    /// Admin is an explicit cross-resource override; caller-supplied route IDs are never trusted.
    /// </summary>
    public static bool CanAccessResource(this ClaimsPrincipal user, string claimName, int resourceId)
    {
        if (user.IsInRole("admin"))
            return true;

        var value = user.FindFirst(claimName)?.Value;
        return int.TryParse(value, out var identityResourceId) && identityResourceId == resourceId;
    }
    public static async Task<bool> CanManageRestaurantAsync(
        this ClaimsPrincipal user,
        FoodDeliveryDbContext db,
        int restaurantId,
        CancellationToken cancellationToken)
    {
        if (user.IsInRole("admin"))
            return true;

        var ownerClaim = user.FindFirst("owner_id")?.Value;
        return int.TryParse(ownerClaim, out var ownerId) &&
               await db.Restaurants.AnyAsync(
                   restaurant => restaurant.Id == restaurantId && restaurant.OwnerId == ownerId,
                   cancellationToken);
    }
}
