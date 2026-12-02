export interface OwnerOrderLine {
  productId: number;
  productName: string;
  quantity: number;
  unitPrice: number;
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
}

export interface OwnerDelivery {
  id: number;
  date: string;
  status: 'Pending' | 'Done' | 'Broken' | 'Cancelled' | string;
  deliveryManId: number;
  deliveryManName: string;
  deliveryManSpeed: number;
  deliveryPrice: number;
}

export interface DeliveryManSearchResult {
  id: number;
  name: string;
  speed: number;
  price: number;
  isAvailable: boolean;
  activeDeliveries: number;
}
