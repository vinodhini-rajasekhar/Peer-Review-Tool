const ScoreCard = ({ score }) => {
  if (!score) return null

  const getScoreColor = (value) => {
    if (value >= 0.8) return 'text-emerald-700'
    if (value >= 0.6) return 'text-amber-700'
    return 'text-medical-slate'
  }

  const getScoreBgColor = (value) => {
    if (value >= 0.8) return 'bg-emerald-50 border-emerald-200'
    if (value >= 0.6) return 'bg-amber-50 border-amber-200'
    return 'bg-medical-paper border-medical-border'
  }

  const getScoreBarColor = (value) => {
    if (value >= 0.8) return 'bg-emerald-500'
    if (value >= 0.6) return 'bg-amber-500'
    return 'bg-medical-teal'
  }

  return (
    <div className="card-medical">
      <h2 className="section-title mb-6">Review Quality Score</h2>

      <div className="space-y-4">
        {/* Overall Score */}
        <div className={`p-6 rounded-lg border ${getScoreBgColor(score.overall ?? 0)}`}>
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-lg font-semibold text-medical-navy">Overall Score</h3>
            <span className={`text-3xl font-bold ${getScoreColor(score.overall ?? 0)}`}>
              {Math.round((score.overall ?? 0) * 100)}%
            </span>
          </div>
          <div className="w-full bg-medical-border rounded-full h-3 mt-4">
            <div
              className={`h-3 rounded-full ${getScoreBarColor(score.overall)}`}
              style={{ width: `${(score.overall ?? 0) * 100}%` }}
            />
          </div>
        </div>

        {/* Individual Scores */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            { key: 'evidence_anchoring', label: 'Evidence Anchoring' },
            { key: 'actionability', label: 'Actionability' },
            { key: 'structure_completeness', label: 'Structure Completeness' },
            { key: 'interpretation_check', label: 'Interpretation Check' },
          ].map(({ key, label }) => {
            const value = score[key] ?? 0
            return (
              <div key={key} className={`p-4 rounded-lg border ${getScoreBgColor(value)}`}>
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-semibold text-medical-slate text-sm">{label}</h4>
                  <span className={`text-xl font-bold ${getScoreColor(value)}`}>
                    {Math.round(value * 100)}%
                  </span>
                </div>
                <div className="w-full bg-medical-border rounded-full h-2">
                  <div
                    className={`h-2 rounded-full ${getScoreBarColor(value)}`}
                    style={{ width: `${value * 100}%` }}
                  />
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

export default ScoreCard
