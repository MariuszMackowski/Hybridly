import { Link } from 'react-router-dom'
import { useArchiveTemplate, useTemplates } from '../../api/hooks'
import BackButton from '../../components/BackButton'

export default function TemplatesPage() {
  const templates = useTemplates()
  const archive = useArchiveTemplate()
  const list = templates.data ?? []
  return (
    <div className="page stack">
      <BackButton to="/settings" label="Settings" />
      <div className="row spread">
        <h1>Templates</h1>
        <Link to="/templates/new" className="btn btn-small btn-primary row">
          + New
        </Link>
      </div>
      {list.map((t) => (
        <div key={t.id} className="card row spread">
          <Link to={`/templates/${t.id}`} className="stack">
            <strong>{t.name}</strong>
            <span className="muted">{t.slots.map((s) => s.exercise_name).join(' · ') || 'No exercises'}</span>
          </Link>
          <button
            className="btn-small btn-danger"
            onClick={() => window.confirm(`Archive ${t.name}? History stays.`) && archive.mutate(t.id)}
          >
            Archive
          </button>
        </div>
      ))}
    </div>
  )
}
