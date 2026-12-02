import { useState } from 'react'
import { useSetTreadmill } from '../../api/hooks'
import type { ActivityDetail } from '../../api/types'
import { formatPace } from '../../lib/format'

/** Seconds per km from "m:ss", or null when not a valid pace. */
function parsePace(text: string): number | null {
  const match = /^(\d{1,2}):([0-5]\d)$/.exec(text.trim())
  return match ? Number(match[1]) * 60 + Number(match[2]) : null
}

const kmText = (meters: number | null) => (meters ? (meters / 1000).toFixed(2) : '')

/**
 * Treadmill flag with the distance the treadmill showed. Time is fixed, so distance and
 * average pace are two views of one number: editing either recomputes the other.
 */
export default function TreadmillCard(props: { activity: ActivityDetail }) {
  const a = props.activity
  const save = useSetTreadmill(a.id)
  const [treadmill, setTreadmill] = useState(a.treadmill)
  const [km, setKm] = useState(kmText(a.distance_m))
  const [pace, setPace] = useState(formatPace(a.avg_pace_s_per_km))

  const meters = Number(km.replace(',', '.')) * 1000
  const valid = !treadmill || (Number.isFinite(meters) && meters > 0)
  const dirty = treadmill !== a.treadmill || (treadmill && Math.abs(meters - (a.distance_m ?? 0)) >= 1)

  const changeKm = (text: string) => {
    setKm(text)
    const m = Number(text.replace(',', '.')) * 1000
    if (m > 0) setPace(formatPace(a.duration_s / (m / 1000)))
  }
  const changePace = (text: string) => {
    setPace(text)
    const seconds = parsePace(text)
    if (seconds) setKm((a.duration_s / seconds).toFixed(2))
  }
  const submit = () =>
    save.mutate(
      { treadmill, distance_m: treadmill ? Math.round(meters) : null },
      {
        onSuccess: (updated) => {
          setKm(kmText(updated.distance_m))
          setPace(formatPace(updated.avg_pace_s_per_km))
        },
      },
    )

  return (
    <div className="card stack">
      <label className="row check-item">
        <input type="checkbox" checked={treadmill} onChange={(e) => setTreadmill(e.target.checked)} />
        Treadmill
      </label>
      {treadmill && (
        <div className="row">
          <label>
            Distance (km)
            <input inputMode="decimal" value={km} onChange={(e) => changeKm(e.target.value)} />
          </label>
          <label>
            Avg pace (/km)
            <input inputMode="numeric" placeholder="m:ss" value={pace} onChange={(e) => changePace(e.target.value)} />
          </label>
        </div>
      )}
      {treadmill && <span className="muted">Laps and charts are scaled to this distance; not counted in records.</span>}
      {save.isError && <span className="banner">{save.error.message}</span>}
      {dirty && (
        <button className="btn-primary" disabled={!valid || save.isPending} onClick={submit}>
          Save
        </button>
      )}
    </div>
  )
}
