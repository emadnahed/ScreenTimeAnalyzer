import { ReactNode } from 'react'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { cn, formatChange, getChangeColor } from '@/lib/utils'
import SparklineChart from '@/components/charts/SparklineChart'

interface StatCardProps {
  title: string
  value: string
  subtitle?: string
  change?: number | null
  icon?: ReactNode
  sparklineData?: number[]
  className?: string
}

export default function StatCard({
  title,
  value,
  subtitle,
  change,
  icon,
  sparklineData,
  className,
}: StatCardProps) {
  const getTrendIcon = () => {
    if (change === null || change === undefined) return null
    if (change > 0) return <TrendingUp className="w-4 h-4" />
    if (change < 0) return <TrendingDown className="w-4 h-4" />
    return <Minus className="w-4 h-4" />
  }

  return (
    <div className={cn('card card-hover', className)}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-sm text-muted font-medium">{title}</p>
          <p className="text-2xl font-bold text-white mt-1">{value}</p>
          {subtitle && (
            <p className="text-sm text-muted mt-1">{subtitle}</p>
          )}
          {change !== undefined && (
            <div className={cn('flex items-center gap-1 mt-2', getChangeColor(change))}>
              {getTrendIcon()}
              <span className="text-sm font-medium">{formatChange(change)}</span>
              <span className="text-sm text-muted">vs last week</span>
            </div>
          )}
        </div>
        {icon && (
          <div className="w-12 h-12 bg-accent/10 rounded-xl flex items-center justify-center text-accent">
            {icon}
          </div>
        )}
      </div>
      {sparklineData && sparklineData.length > 0 && (
        <div className="mt-4">
          <SparklineChart data={sparklineData} />
        </div>
      )}
    </div>
  )
}
