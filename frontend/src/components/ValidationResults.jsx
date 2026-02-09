import { CheckCircle, XCircle, ClipboardCheck } from 'lucide-react'

const ValidationResults = ({ validation }) => {
  if (!validation) return null

  const getStatusIcon = (valid) => {
    if (valid) {
      return <CheckCircle className="w-6 h-6 text-emerald-600 shrink-0" />
    }
    return <XCircle className="w-6 h-6 text-amber-600 shrink-0" />
  }

  const getStatusBorder = (valid) => {
    return valid ? 'border-l-emerald-500 bg-emerald-50/50' : 'border-l-amber-500 bg-amber-50/50'
  }

  return (
    <div className="card-medical">
      <h2 className="section-title mb-6 flex items-center gap-2">
        <ClipboardCheck className="w-5 h-5 text-medical-teal" />
        Validation Results
      </h2>

      <div className="space-y-4">
        {[
          { key: 'evidence_anchoring', label: 'Evidence Anchoring', sub: 'concerns_checked', subLabel: 'concerns checked', showIssues: true },
          { key: 'actionability', label: 'Actionability', sub: 'concerns_checked', subLabel: 'concerns checked', showIssues: true },
          { key: 'interpretation_check', label: 'Interpretation Check', showIssues: true },
          { key: 'structure_completeness', label: 'Structure Completeness', missing: 'missing_sections' },
          { key: 'statistical_assessment', label: 'Statistical Assessment', missing: 'missing_fields' },
        ].map(({ key, label, sub, subLabel, showIssues, missing }) => {
          const data = validation[key]
          const valid = data?.valid
          return (
            <div
              key={key}
              className={`p-4 rounded-lg border border-medical-border border-l-4 ${getStatusBorder(valid)}`}
            >
              <div className="flex items-center justify-between mb-2">
                <h3 className="font-semibold text-medical-navy">{label}</h3>
                {getStatusIcon(valid)}
              </div>
              {sub && data?.[sub] != null && (
                <p className="text-sm text-medical-slateLight mb-1">
                  {data[sub]} {subLabel}
                </p>
              )}
              {showIssues && data?.issues?.length > 0 && (
                <ul className="mt-2 list-disc list-inside text-sm text-medical-slate">
                  {data.issues.map((issue, idx) => (
                    <li key={idx}>{issue}</li>
                  ))}
                </ul>
              )}
              {missing && data?.[missing]?.length > 0 && (
                <ul className="mt-2 list-disc list-inside text-sm text-medical-slate">
                  {data[missing].map((item, idx) => (
                    <li key={idx}>Missing: {item}</li>
                  ))}
                </ul>
              )}
            </div>
          )
        })}

        {/* Overall Status */}
        <div
          className={`p-4 rounded-lg border border-medical-border border-l-4 ${
            validation.overall_valid ? 'border-l-emerald-500 bg-emerald-50/50' : 'border-l-amber-500 bg-amber-50/50'
          }`}
        >
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-medical-navy">Overall Validation Status</h3>
            {validation.overall_valid ? (
              <CheckCircle className="w-8 h-8 text-emerald-600 shrink-0" />
            ) : (
              <XCircle className="w-8 h-8 text-amber-600 shrink-0" />
            )}
          </div>
          <p className="mt-2 text-sm text-medical-slate">
            {validation.overall_valid
              ? 'Review meets all validation requirements'
              : 'Review has some validation issues that should be addressed'}
          </p>
        </div>
      </div>
    </div>
  )
}

export default ValidationResults
