import { OrderDto } from './order.dto';

export interface DeliveryManCommand {
  delivery: {
    id: number;
    date: string;
    status: string;
    price: number | null;
    foodOrderId: number;
    deliveryManId: number;
    deliveryManName: string;
  };
  order: OrderDto;
}
