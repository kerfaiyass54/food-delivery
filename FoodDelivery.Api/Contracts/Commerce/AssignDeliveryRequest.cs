using System.ComponentModel.DataAnnotations;
namespace FoodDelivery.Api.Contracts.Commerce;
public sealed record AssignDeliveryRequest([Range(1,int.MaxValue)] int DeliveryManId);
