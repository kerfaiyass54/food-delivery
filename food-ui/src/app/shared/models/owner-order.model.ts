export interface OwnerOrderLine { productId:number; productName:string; quantity:number; unitPrice:number; }
export interface OwnerDeliverySummary { id:number; status:string; deliveryManId:number; deliveryManName:string; date:string; }
export interface OwnerOrder {
 id:number; date:string; time:string; status:string; clientId:number; clientName:string;
 chefId:number; chefName:string; totalPrice:number; products:OwnerOrderLine[]; delivery:OwnerDeliverySummary|null;
}
export interface DeliveryManSearchResult { id:number; name:string; speed:number; price:number; isAvailable:boolean; activeDeliveries:number; }
