import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, ChevronRight, Flag, Loader2 } from 'lucide-react'
import { candidateService, jobService } from '../services/apiServices'
import JobStatusBadge from '../components/dashboard/JobStatusBadge'
import ScoreRing from '../components/candidates/ScoreRing'

export default function JobResultsPage() {
  const { jobId } = useParams<{ jobId: string }>()
  const navigate = useNavigate()
  const [minScore, setMinScore] = useState<number>(0)

  const { data: job } = useQuery({
    queryKey: ['job', jobId],
    queryFn: () => jobService.getJob(jobId!),
    refetchInterval: (data) =>
      data?.status === 'completed' || data?.status === 'failed' ? false : 3000,
  })

  const { data: candidateData, refetch: refetchCandidates } = useQuery({
    queryKey: ['candidates', jobId, minScore],
    queryFn: () =>
      candidateService.listCandidates({
        job_id: jobId,
        status: 'completed',
        min_score: minScore || undefined,
        page_size: 50,
      }),
  })

  const candidates = candidateData?.candidates ?? []
  const isProcessing = job?.status === 'processing' || job?.status === 'pending'

  // Re-fetch candidates when job finishes
  useEffect(() => {
    if (job?.status === 'completed' || job?.status === 'partial') {
      refetchCandidates()
    }
  }, [job?.status])

  const progress =
    job?.total_candidates > 0
      ? Math.round((job.processed_candidates / job.total_candidates) * 100)
      : 0

  return (
    <div className="p-8 space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button
          onClick={() => navigate('/dashboard')}
          className="btn-secondary p-2"
        >
          <ArrowLeft className="w-4 h-4" />
        </button>
        <div className="flex-1">
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-semibold text-slate-900">
              {job?.jd_path?.split('/').pop() ?? 'Scoring Job'}
            </h1>
            {job && <JobStatusBadge status={job.status} />}
          </div>
          <p className="text-sm text-slate-500 mt-0.5">
            {job?.total_candidates} candidates · created {job && new Date(job.created_at).toLocaleString()}
          </p>
        </div>
      </div>

      {/* Progress bar (while processing) */}
      {isProcessing && (
        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between text-sm">
            <span className="flex items-center gap-2 text-slate-600">
              <Loader2 className="w-4 h-4 animate-spin text-brand-600" />
              Scoring candidates…
            </span>
            <span className="font-medium text-slate-900">
              {job?.processed_candidates ?? 0} / {job?.total_candidates ?? 0}
            </span>
          </div>
          <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-brand-600 rounded-full transition-all duration-700"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-xs text-slate-400">Results appear as each candidate is processed.</p>
        </div>
      )}

      {/* Filters */}
      {candidates.length > 0 && (
        <div className="flex items-center gap-4">
          <label className="text-sm text-slate-600 flex items-center gap-2">
            Minimum ATS score:
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="w-32 accent-brand-600"
            />
            <span className="font-medium w-10 text-slate-900">{minScore}%</span>
          </label>
          <span className="text-sm text-slate-400 ml-auto">
            Showing {candidates.length} candidate{candidates.length !== 1 ? 's' : ''}
          </span>
        </div>
      )}

      {/* Candidate list */}
      {candidates.length === 0 && !isProcessing ? (
        <div className="card p-12 text-center text-slate-400">
          <p className="text-sm">No completed candidates yet. Check back shortly.</p>
        </div>
      ) : (
        <div className="card divide-y divide-slate-100">
          {candidates.map((c: any) => (
            <div
              key={c.id}
              onClick={() => navigate(`/candidates/${c.id}`)}
              className="flex items-center gap-5 px-6 py-4 hover:bg-slate-50 cursor-pointer transition-colors"
            >
              {/* Score ring */}
              <ScoreRing score={c.ats_score ?? 0} size={52} />

              {/* Info */}
              <div className="flex-1 min-w-0">
                <p className="font-medium text-slate-900 truncate">
                  {c.name ?? 'Unknown Candidate'}
                </p>
                <p className="text-xs text-slate-500 truncate mt-0.5">
                  {[c.email, c.location].filter(Boolean).join(' · ')}
                </p>
              </div>

              {/* Skills matched */}
              <div className="hidden sm:flex flex-wrap gap-1 max-w-xs justify-end">
                {(c.skills_matched ?? []).slice(0, 4).map((s: string) => (
                  <span key={s} className="badge-green">{s}</span>
                ))}
                {(c.skills_matched ?? []).length > 4 && (
                  <span className="badge-gray">+{c.skills_matched.length - 4}</span>
                )}
              </div>

              {/* LinkedIn flag */}
              <span className={c.linkedin_flag === 'green' ? 'badge-green' : 'badge-red'}>
                <Flag className="w-3 h-3" />
                {c.linkedin_flag === 'green' ? 'Green' : 'Red'}
              </span>

              <ChevronRight className="w-4 h-4 text-slate-300 shrink-0" />
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
