import { useState } from 'react'
import { ChevronDown, ChevronUp, CheckCircle, XCircle, AlertTriangle, Info } from 'lucide-react'

const ReviewDisplay = ({ review }) => {
  const [expandedSections, setExpandedSections] = useState({
    summary: true,
    strengths: true,
    concerns: true,
    minor: false,
    stats: true,
    interpretation: true
  })

  const toggleSection = (section) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }))
  }

  const getRecommendationStyle = (rec) => {
    const styles = {
      'Accept': 'border-l-emerald-500 bg-emerald-50',
      'Minor Revisions': 'border-l-medical-teal bg-medical-paper',
      'Major Revisions': 'border-l-amber-500 bg-amber-50',
      'Reject': 'border-l-red-500 bg-red-50'
    }
    return styles[rec] || 'border-l-medical-teal bg-medical-paper'
  }

  const SectionHeader = ({ section, title, icon: Icon }) => (
    <button
      onClick={() => toggleSection(section)}
      className="w-full flex items-center justify-between text-left py-1"
    >
      <h2 className="section-title flex items-center gap-2">
        {Icon && <Icon className="w-5 h-5 text-medical-teal shrink-0" />}
        {title}
      </h2>
      {expandedSections[section] ? (
        <ChevronUp className="w-5 h-5 text-medical-slateLight shrink-0" />
      ) : (
        <ChevronDown className="w-5 h-5 text-medical-slateLight shrink-0" />
      )}
    </button>
  )

  return (
    <div className="space-y-6">
      {/* Overall Recommendation */}
      <div className={`card border-l-4 ${getRecommendationStyle(review.overall_recommendation)}`}>
        <div className="flex items-center justify-between gap-4">
          <div>
            <h3 className="text-sm font-semibold text-medical-slateLight mb-1">Overall Recommendation</h3>
            <p className="text-xl font-bold text-medical-navy">{review.overall_recommendation}</p>
          </div>
          {review.overall_recommendation === 'Accept' && <CheckCircle className="w-10 h-10 text-emerald-600 shrink-0" />}
          {review.overall_recommendation === 'Reject' && <XCircle className="w-10 h-10 text-red-600 shrink-0" />}
          {(review.overall_recommendation === 'Minor Revisions' || review.overall_recommendation === 'Major Revisions') &&
            <AlertTriangle className="w-10 h-10 text-amber-600 shrink-0" />}
        </div>
        <p className="mt-4 text-sm text-medical-slate leading-relaxed">{review.recommendation_rationale ?? '—'}</p>
      </div>

      {/* Summary */}
      <div className="card-medical">
        <SectionHeader section="summary" title="Summary of the Article" icon={Info} />
        {expandedSections.summary && (
          <div className="mt-4 space-y-3 text-medical-slate">
            <div>
              <h4 className="font-semibold text-medical-navy text-sm mb-1">Research Question</h4>
              <p className="text-sm">{review.summary?.research_question ?? '—'}</p>
            </div>
            <div>
              <h4 className="font-semibold text-medical-navy text-sm mb-1">Study Design</h4>
              <p className="text-sm">{review.summary?.study_design ?? '—'}</p>
            </div>
            <div>
              <h4 className="font-semibold text-medical-navy text-sm mb-1">Principal Findings</h4>
              <p className="text-sm">{review.summary?.principal_findings ?? '—'}</p>
            </div>
          </div>
        )}
      </div>

      {/* Major Strengths */}
      <div className="card-medical">
        <SectionHeader section="strengths" title="Major Strengths" icon={CheckCircle} />
        {expandedSections.strengths && (
          <div className="mt-4 space-y-4">
            {review.major_strengths?.map((strength, idx) => (
              <div key={idx} className="p-4 rounded-lg border border-medical-border border-l-4 border-l-emerald-500 bg-emerald-50/30">
                <p className="font-semibold text-medical-navy mb-2">{strength.strength}</p>
                <p className="text-sm text-medical-slate">
                  <span className="font-medium text-medical-navy">Evidence:</span> {strength.evidence}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Major Concerns */}
      <div className="card-medical">
        <SectionHeader section="concerns" title="Major Concerns and Recommendations" icon={AlertTriangle} />
        {expandedSections.concerns && (
          <div className="mt-4 space-y-4">
            {review.major_concerns?.map((concern, idx) => (
              <div key={idx} className="p-4 rounded-lg border border-medical-border border-l-4 border-l-amber-500 bg-amber-50/30">
                <h4 className="font-semibold text-medical-navy mb-2">
                  Concern #{idx + 1}: {concern.concern}
                </h4>
                <div className="mb-3 text-sm text-medical-slate">
                  <p className="mb-1"><span className="font-medium text-medical-navy">Evidence:</span> {concern.evidence}</p>
                  <p><span className="font-medium text-medical-navy">Rationale:</span> {concern.rationale}</p>
                </div>
                <div className="mt-3 pt-3 border-t border-medical-border">
                  <p className="font-medium text-medical-navy text-sm mb-2">Recommendations</p>
                  <ul className="list-disc list-inside space-y-1 text-sm text-medical-slate">
                    {concern.recommendations?.map((rec, recIdx) => (
                      <li key={recIdx}>{rec}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Minor Issues */}
      <div className="card-medical">
        <SectionHeader section="minor" title="Minor Issues and Editorial Suggestions" />
        {expandedSections.minor && (
          <div className="mt-4 space-y-3">
            {review.minor_issues?.map((issue, idx) => (
              <div key={idx} className="p-3 rounded-lg border border-medical-border border-l-4 border-l-medical-teal bg-medical-paper">
                <p className="font-medium text-medical-navy">{issue.issue}</p>
                <p className="text-sm text-medical-slate mt-1"><span className="font-medium">Location:</span> {issue.location}</p>
                <p className="text-sm text-medical-slate"><span className="font-medium">Suggestion:</span> {issue.suggestion}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Statistical Assessment */}
      <div className="card-medical">
        <SectionHeader section="stats" title="Statistical Assessment" />
        {expandedSections.stats && review.statistical_assessment && (
          <div className="mt-4 space-y-3 text-medical-slate">
            {['test_appropriateness', 'confounders_handling', 'missing_data', 'significance_vs_relevance'].map(key => (
              <div key={key}>
                <h4 className="font-semibold text-medical-navy text-sm mb-1">{key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</h4>
                <p className="text-sm">{review.statistical_assessment[key] ?? '—'}</p>
              </div>
            ))}
            {review.statistical_assessment.additional_info_needed && (
              <div className="p-3 rounded-lg border border-medical-border border-l-4 border-l-medical-teal bg-medical-paper">
                <h4 className="font-semibold text-medical-navy text-sm mb-1">Additional Information Needed</h4>
                <p className="text-sm">{review.statistical_assessment.additional_info_needed}</p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Interpretation Check */}
      <div className="card-medical">
        <SectionHeader section="interpretation" title="Interpretation and Conclusions Check" />
        {expandedSections.interpretation && review.interpretation_check && (
          <div className="mt-4 space-y-3">
            <div className="p-4 rounded-lg border border-medical-border bg-medical-paper">
              <h4 className="font-semibold text-medical-navy mb-2">
                Overall Assessment: {review.interpretation_check.overall_assessment?.replace(/_/g, ' ').toUpperCase() ?? '—'}
              </h4>
              <p className="text-sm text-medical-slate">{review.interpretation_check.justification ?? '—'}</p>
            </div>
            {review.interpretation_check.examples?.length > 0 && (
              <div>
                <h4 className="font-semibold text-medical-navy text-sm mb-2">Examples</h4>
                <ul className="list-disc list-inside space-y-1 text-sm text-medical-slate">
                  {review.interpretation_check.examples.map((example, idx) => (
                    <li key={idx}>{example}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default ReviewDisplay
