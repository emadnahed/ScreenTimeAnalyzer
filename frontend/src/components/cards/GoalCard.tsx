import { Target, AlertCircle, CheckCircle } from 'lucide-react'
import { cn, formatMinutes } from '@/lib/utils'
import type { Goal } from '@/services/api'

interface GoalCardProps {
  goal: Goal
  onEdit?: () => void
  onDelete?: () => void
}

export default function GoalCard({ goal, onEdit: _onEdit, onDelete: _onDelete }: GoalCardProps) {
  const progress = Math.min(goal.progress_percentage, 100)

  const getStatusColor = () => {
    if (goal.is_exceeded) return 'text-error'
    if (goal.is_warning) return 'text-warning'
    return 'text-success'
  }

  const getProgressColor = () => {
    if (goal.is_exceeded) return 'bg-error'
    if (goal.is_warning) return 'bg-warning'
    return 'bg-success'
  }

  const getStatusIcon = () => {
    if (goal.is_exceeded) return <AlertCircle className="w-5 h-5 text-error" />
    if (goal.progress_percentage >= 100) return <CheckCircle className="w-5 h-5 text-success" />
    return <Target className="w-5 h-5 text-accent" />
  }

  return (
    <div className="card card-hover">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className={cn(
            'w-10 h-10 rounded-xl flex items-center justify-center',
            goal.is_exceeded ? 'bg-error/10' : goal.is_warning ? 'bg-warning/10' : 'bg-accent/10'
          )}>
            {getStatusIcon()}
          </div>
          <div>
            <h3 className="font-semibold text-white">{goal.name}</h3>
            <p className="text-sm text-muted">
              {goal.goal_type === 'app' && goal.app_name
                ? goal.app_name
                : goal.goal_type === 'category' && goal.category_name
                  ? goal.category_name
                  : 'Total usage'}
              {' '}&bull; {goal.period}
            </p>
          </div>
        </div>
        <div className="text-right">
          <p className={cn('font-bold', getStatusColor())}>
            {formatMinutes(goal.current_progress)}
          </p>
          <p className="text-sm text-muted">
            / {formatMinutes(goal.target_minutes)}
          </p>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="mt-4">
        <div className="h-2 bg-surface-light rounded-full overflow-hidden">
          <div
            className={cn('h-full rounded-full transition-all duration-500', getProgressColor())}
            style={{ width: `${progress}%` }}
          />
        </div>
        <div className="flex justify-between mt-2">
          <span className="text-sm text-muted">
            {goal.progress_percentage.toFixed(0)}% used
          </span>
          <span className="text-sm text-muted">
            {goal.is_exceeded
              ? `${formatMinutes(goal.current_progress - goal.target_minutes)} over`
              : `${formatMinutes(goal.target_minutes - goal.current_progress)} remaining`}
          </span>
        </div>
      </div>
    </div>
  )
}
