export interface OwnerOrderLine {
  productId: number;
  productName: string;
  quantity: number;
}

export interface OwnerDelivery {
  id: number;
  date: string;
  status: 'Pending' | 'Done' | 'Broken' | 'Cancelled' | string;
  foodOrderId: number;
  deliveryManId: number;
  deliveryManName: string;
}

export interface OwnerOrder {
  id: number;
  clientId: number;
  chefId: number;
  date: string;
  time: string;
  totalPrice: number;
  status: string;
  products: OwnerOrderLine[];
  delivery: OwnerDelivery | null;
}

export interface DeliveryManSearchResult {
  id: number;
  name: string;
  speed: number;
  price: number;
}
