// Short names for the types generated from the API. Run `make types` after changing the API.
import type { components } from './schema'

type Schemas = components['schemas']

export type AircraftDetail = Schemas['AircraftDetail']
export type AircraftSummary = Schemas['AircraftSummary']
export type Answer = Schemas['Answer']
export type DataGaps = Schemas['DataGaps']
export type Downtime = Schemas['Downtime']
export type DowntimeDriver = Schemas['DowntimeDriver']
export type Fleet = Schemas['Fleet']
export type HistoryEvent = Schemas['HistoryEvent']
export type InspectionDue = Schemas['InspectionDue']
export type IssuePart = Schemas['IssuePart']
export type MonthlyHours = Schemas['MonthlyHours']
export type OpenWorkOrder = Schemas['OpenWorkOrder']
export type RecurringFailure = Schemas['RecurringFailure']
export type StockBin = Schemas['StockBin']
export type Status = AircraftSummary['status']
