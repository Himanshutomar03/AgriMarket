export function isValidPhoneNumber(phone: string) {
  return phone.replace(/\s+/g, '').length >= 10;
}

export function isValidLotQuantity(quantity: number) {
  return Number.isFinite(quantity) && quantity > 0;
}
