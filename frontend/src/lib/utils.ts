import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatMinutes(minutes: number): string {
  if (minutes < 60) {
    return `${minutes}m`
  }
  const hours = Math.floor(minutes / 60)
  const mins = minutes % 60
  if (mins === 0) {
    return `${hours}h`
  }
  return `${hours}h ${mins}m`
}

export function formatHours(hours: number): string {
  return `${hours.toFixed(1)}h`
}

export function formatPercentage(value: number): string {
  return `${value.toFixed(1)}%`
}

export function formatChange(value: number | null): string {
  if (value === null) return '-'
  const sign = value >= 0 ? '+' : ''
  return `${sign}${value.toFixed(1)}%`
}

export function getChangeColor(value: number | null): string {
  if (value === null) return 'text-muted'
  if (value > 0) return 'text-error'
  if (value < 0) return 'text-success'
  return 'text-muted'
}
