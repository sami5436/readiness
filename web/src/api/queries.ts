// React Query keeps server data in one cache, so every page shows the same numbers.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { get, post, postForAnswer } from './client'
import type { AircraftDetail, Answer, DataGaps, Downtime, Fleet, IssuePart, StockBin } from './types'

export type DowntimeGrouping = 'part' | 'condition' | 'base'

export const useFleet = () => useQuery({ queryKey: ['fleet'], queryFn: () => get<Fleet>('/fleet') })

export const useAircraft = (tail: string) =>
  useQuery({
    queryKey: ['aircraft', tail],
    queryFn: () => get<AircraftDetail>(`/aircraft/${encodeURIComponent(tail)}`),
  })

export const useDowntime = (by: DowntimeGrouping) =>
  useQuery({
    queryKey: ['downtime', by],
    queryFn: () => get<Downtime>(`/downtime?by=${by}`),
    placeholderData: (previous) => previous, // keep the old ranking on screen while the new one loads
  })

export const useDataGaps = () =>
  useQuery({ queryKey: ['data-gaps'], queryFn: () => get<DataGaps>('/data-gaps') })

export const useAnswer = (question: string) =>
  useQuery({
    queryKey: ['answer', question],
    queryFn: () => postForAnswer<Answer>('/questions', { question }),
    retry: false, // each try can use up one of the model's free requests
    refetchOnWindowFocus: false,
  })

export const useStockForOrder = (order: number) =>
  useQuery({
    queryKey: ['stock', order],
    queryFn: () => get<StockBin[]>(`/work-orders/${order}/stock`),
  })

/** Any action can change any page, so a success refreshes everything on screen. */
function useAction<Input>(send: (input: Input) => Promise<void>) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: send,
    // Not returned, so a dialog can close at once instead of waiting for the refresh.
    onSuccess: () => {
      void cache.invalidateQueries()
    },
  })
}

export const useIssuePart = (order: number) =>
  useAction((body: IssuePart) => post(`/work-orders/${order}/parts`, body))

export const useFinishRepair = () =>
  useAction((order: number) => post(`/work-orders/${order}/complete`))

export const useResetDemo = () => useAction(() => post('/demo/reset'))
