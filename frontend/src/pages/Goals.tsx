import { useState } from 'react'
import { Plus, Edit2, Trash2, Target } from 'lucide-react'
import GoalCard from '@/components/cards/GoalCard'
import Button from '@/components/ui/Button'
import Input from '@/components/ui/Input'
import Select from '@/components/ui/Select'
import Modal from '@/components/ui/Modal'
import { useGoals, useCreateGoal, useUpdateGoal, useDeleteGoal } from '@/hooks/useGoals'
import { useQuery } from '@tanstack/react-query'
import { categoriesApi, usageApi, GoalCreate } from '@/services/api'

export default function Goals() {
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingGoal, setEditingGoal] = useState<number | null>(null)
  const [formData, setFormData] = useState<Partial<GoalCreate>>({
    name: '',
    target_minutes: 60,
    goal_type: 'app',
    period: 'daily',
    app_name: '',
    category_id: undefined,
  })

  const { data: goals, isLoading } = useGoals(false)
  const { data: categories } = useQuery({
    queryKey: ['categories'],
    queryFn: categoriesApi.getAll,
  })
  const { data: apps } = useQuery({
    queryKey: ['apps'],
    queryFn: usageApi.getApps,
  })

  const createGoal = useCreateGoal()
  const updateGoal = useUpdateGoal()
  const deleteGoal = useDeleteGoal()

  const activeGoals = goals?.filter((g) => g.is_active) || []
  const inactiveGoals = goals?.filter((g) => !g.is_active) || []

  const handleOpenCreate = () => {
    setEditingGoal(null)
    setFormData({
      name: '',
      target_minutes: 60,
      goal_type: 'app',
      period: 'daily',
      app_name: '',
      category_id: undefined,
    })
    setIsModalOpen(true)
  }

  const handleOpenEdit = (goalId: number) => {
    const goal = goals?.find((g) => g.id === goalId)
    if (goal) {
      setEditingGoal(goalId)
      setFormData({
        name: goal.name,
        target_minutes: goal.target_minutes,
        goal_type: goal.goal_type,
        period: goal.period,
        app_name: goal.app_name || '',
        category_id: goal.category_id || undefined,
      })
      setIsModalOpen(true)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    const data: GoalCreate = {
      name: formData.name!,
      target_minutes: formData.target_minutes!,
      goal_type: formData.goal_type!,
      period: formData.period!,
      app_name: formData.goal_type === 'app' ? formData.app_name : undefined,
      category_id: formData.goal_type === 'category' ? formData.category_id : undefined,
    }

    if (editingGoal) {
      await updateGoal.mutateAsync({ id: editingGoal, goal: data })
    } else {
      await createGoal.mutateAsync(data)
    }

    setIsModalOpen(false)
  }

  const handleDelete = async (goalId: number) => {
    if (confirm('Are you sure you want to delete this goal?')) {
      await deleteGoal.mutateAsync(goalId)
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-muted">Loading...</div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Goals</h1>
          <p className="text-muted">Set and track usage limits</p>
        </div>
        <Button onClick={handleOpenCreate}>
          <Plus className="w-4 h-4 mr-2" />
          New Goal
        </Button>
      </div>

      {/* Active Goals */}
      <div>
        <h2 className="text-lg font-semibold text-white mb-4">Active Goals</h2>
        {activeGoals.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {activeGoals.map((goal) => (
              <div key={goal.id} className="relative group">
                <GoalCard goal={goal} />
                <div className="absolute top-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity flex gap-2">
                  <button
                    onClick={() => handleOpenEdit(goal.id)}
                    className="p-2 bg-surface-light rounded-lg text-muted hover:text-white"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(goal.id)}
                    className="p-2 bg-surface-light rounded-lg text-muted hover:text-error"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="card text-center py-12">
            <Target className="w-12 h-12 text-muted mx-auto mb-4" />
            <p className="text-muted mb-4">No active goals</p>
            <Button onClick={handleOpenCreate}>Create your first goal</Button>
          </div>
        )}
      </div>

      {/* Inactive Goals */}
      {inactiveGoals.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold text-white mb-4">Inactive Goals</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {inactiveGoals.map((goal) => (
              <div key={goal.id} className="opacity-60">
                <GoalCard goal={goal} />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Create/Edit Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingGoal ? 'Edit Goal' : 'Create Goal'}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Goal Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g., Limit Social Media"
            required
          />

          <Select
            label="Goal Type"
            value={formData.goal_type}
            onChange={(e) => setFormData({ ...formData, goal_type: e.target.value })}
            options={[
              { value: 'app', label: 'Specific App' },
              { value: 'category', label: 'Category' },
              { value: 'total', label: 'Total Usage' },
            ]}
          />

          {formData.goal_type === 'app' && (
            <Select
              label="App"
              value={formData.app_name}
              onChange={(e) => setFormData({ ...formData, app_name: e.target.value })}
              options={[
                { value: '', label: 'Select an app' },
                ...(apps?.map((app) => ({ value: app, label: app })) || []),
              ]}
            />
          )}

          {formData.goal_type === 'category' && (
            <Select
              label="Category"
              value={formData.category_id?.toString() || ''}
              onChange={(e) => setFormData({ ...formData, category_id: Number(e.target.value) })}
              options={[
                { value: '', label: 'Select a category' },
                ...(categories?.map((cat) => ({ value: cat.id.toString(), label: cat.name })) || []),
              ]}
            />
          )}

          <Input
            label="Target (minutes)"
            type="number"
            value={formData.target_minutes}
            onChange={(e) => setFormData({ ...formData, target_minutes: Number(e.target.value) })}
            min={1}
            required
          />

          <Select
            label="Period"
            value={formData.period}
            onChange={(e) => setFormData({ ...formData, period: e.target.value })}
            options={[
              { value: 'daily', label: 'Daily' },
              { value: 'weekly', label: 'Weekly' },
            ]}
          />

          <div className="flex gap-3 pt-4">
            <Button type="button" variant="secondary" onClick={() => setIsModalOpen(false)} className="flex-1">
              Cancel
            </Button>
            <Button type="submit" className="flex-1">
              {editingGoal ? 'Update' : 'Create'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
