export const APP_NAME = 'AgriMarket Intelligence';

export type UserRole = 'farmer' | 'buyer' | 'admin';

export interface PaginationQuery {
  page: number;
  pageSize: number;
}

export interface ApiResponse<T> {
  data: T;
  message: string;
  success: boolean;
}
