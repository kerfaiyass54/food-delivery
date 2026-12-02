export interface OwnerOrderLine {
  productId: number;
  productName: string;
  quantity: number;
  unitPrice: number;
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
  date: string;
  time: string;
  status: string;
  clientId: number;
  clientName: string;
  chefId: number;
  chefName: string;
  totalPrice: number;
  products: OwnerOrderLine[];
  delivery: OwnerDelivery | null;
}

export interface DeliveryManSearchResult {
  id: number;
  name: string;
  speed: number;
  price: number;
  activeDeliveries: number;
}
