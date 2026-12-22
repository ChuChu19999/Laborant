const RAILWAY_TANK_CARS_PATTERN = /^(0|[1-9]\d*)(, (0|[1-9]\d*))*$/;

export const RAILWAY_TANK_CARS_FORMAT_MESSAGE =
  'Укажите номера Ж/Д цистерн в формате 1279, 1367, 8089';

/** Проверить необязательную строку номеров Ж/Д цистерн. */
export function isValidRailwayTankCars(value: string): boolean {
  const trimmed = value.trim();
  return trimmed === '' || RAILWAY_TANK_CARS_PATTERN.test(trimmed);
}
