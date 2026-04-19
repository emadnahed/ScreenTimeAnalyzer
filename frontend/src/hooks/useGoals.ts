import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { goalsApi, GoalCreate } from '@/services/api'

export function useGoals(activeOnly = true) {
  return useQuery({
    queryKey: ['goals', activeOnly],
    queryFn: () => goalsApi.getAll(activeOnly, true),
  })
}

export function useGoal(id: number) {
  return useQuery({
    queryKey: ['goal', id],
    queryFn: () => goalsApi.get(id),
    enabled: !!id,
  })
}

export function useCreateGoal() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (goal: GoalCreate) => goalsApi.create(goal),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['goals'] })
    },
  })
}

export function useUpdateGoal() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, goal }: { id: number; goal: Partial<GoalCreate> }) =>
      goalsApi.update(id, goal),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['goals'] })
    },
  })
}

export function useDeleteGoal() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => goalsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['goals'] })
    },
  })
}

export function useToggleGoal() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, active }: { id: number; active: boolean }) =>
      active ? goalsApi.activate(id) : goalsApi.deactivate(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['goals'] })
    },
  })
}
