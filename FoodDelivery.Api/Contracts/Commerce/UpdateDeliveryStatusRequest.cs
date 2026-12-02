using System.ComponentModel.DataAnnotations;
using FoodDelivery.Api.Entities;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record UpdateDeliveryStatusRequest(
    [property: EnumDataType(typeof(DeliveryStatus))] DeliveryStatus Status);
