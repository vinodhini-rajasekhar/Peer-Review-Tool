from typing import Dict, List, Any
import re


class ReviewValidator:
    def __init__(self):
        pass
    
    def validate_review(self, review: Dict[str, Any]) -> Dict[str, Any]:
        """Validate review against requirements"""
        results = {
            "evidence_anchoring": self._check_evidence_anchoring(review),
            "actionability": self._check_actionability(review),
            "interpretation_check": self._check_interpretation_section(review),
            "structure_completeness": self._check_structure(review),
            "statistical_assessment": self._check_statistical_section(review)
        }
        
        results["overall_valid"] = all([
            results["evidence_anchoring"]["valid"],
            results["actionability"]["valid"],
            results["interpretation_check"]["valid"],
            results["structure_completeness"]["valid"]
        ])
        
        return results
    
    def _check_evidence_anchoring(self, review: Dict) -> Dict:
        """Check if major concerns have evidence citations"""
        concerns = review.get("major_concerns", [])
        issues = []
        
        for i, concern in enumerate(concerns):
            evidence = concern.get("evidence", "")
            evidence = evidence.strip() if isinstance(evidence, str) else str(evidence).strip()
            
            # Check if evidence exists
            if not evidence or evidence.lower() in ["none", "n/a", "no evidence"]:
                issues.append(f"Major concern #{i+1} lacks evidence citation")
                continue
            
        # Check if evidence references manuscript elements
        has_section = bool(re.search(r'section|introduction|methods|results|discussion', evidence, re.I))
        has_table = bool(re.search(r'table\s+\d+', evidence, re.I))
        has_figure = bool(re.search(r'figure\s+\d+', evidence, re.I))
        has_outcome = bool(re.search(r'outcome|variable|result|finding', evidence, re.I))
        
        if not (has_section or has_table or has_figure or has_outcome):
            issues.append(f"Major concern #{i+1} evidence citation is too generic")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "concerns_checked": len(concerns)
        }
    
    def _check_actionability(self, review: Dict) -> Dict:
        """Check if major concerns have actionable recommendations"""
        concerns = review.get("major_concerns", [])
        issues = []
        
        for i, concern in enumerate(concerns):
            recommendations = concern.get("recommendations", [])
            # Handle LLM sometimes returning a single string instead of list
            if isinstance(recommendations, str):
                recommendations = [recommendations] if recommendations.strip() else []
            
            if not recommendations or len(recommendations) == 0:
                issues.append(f"Major concern #{i+1} lacks recommendations")
            else:
                # Check if recommendations are specific
                for j, rec in enumerate(recommendations):
                    rec_str = rec if isinstance(rec, str) else str(rec)
                    if len(rec_str.strip()) < 20:  # Too short to be actionable
                        issues.append(f"Major concern #{i+1}, recommendation #{j+1} is too vague")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "concerns_checked": len(concerns)
        }
    
    def _check_interpretation_section(self, review: Dict) -> Dict:
        """Check if interpretation check section exists and is complete"""
        interpretation = review.get("interpretation_check", {})
        
        required_fields = ["overall_assessment", "justification", "examples"]
        missing = [field for field in required_fields if not interpretation.get(field)]
        
        # Check assessment value
        valid_assessments = ["overstated", "appropriately_cautious", "under_interpreted"]
        assessment = interpretation.get("overall_assessment", "").lower()
        
        issues = []
        if missing:
            issues.append(f"Missing fields in interpretation_check: {', '.join(missing)}")
        if assessment and assessment not in valid_assessments:
            issues.append(f"Invalid overall_assessment value: {assessment}")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues
        }
    
    def _check_structure(self, review: Dict) -> Dict:
        """Check if review has all required sections"""
        required_sections = [
            "summary", "major_strengths", "major_concerns", 
            "minor_issues", "statistical_assessment", 
            "interpretation_check", "overall_recommendation"
        ]
        
        missing = [section for section in required_sections if section not in review]
        
        return {
            "valid": len(missing) == 0,
            "missing_sections": missing
        }
    
    def _check_statistical_section(self, review: Dict) -> Dict:
        """Check if statistical assessment is present"""
        stats = review.get("statistical_assessment", {})
        
        required_fields = [
            "test_appropriateness", "confounders_handling", 
            "missing_data", "significance_vs_relevance"
        ]
        
        missing = [field for field in required_fields if not stats.get(field)]
        
        return {
            "valid": len(missing) == 0,
            "missing_fields": missing
        }
    
    def calculate_score(self, review: Dict, validation_results: Dict) -> Dict[str, float]:
        """Calculate a quality score for the review"""
        scores = {}
        
        # Evidence anchoring score (0-1)
        ev_score = 1.0 if validation_results["evidence_anchoring"]["valid"] else 0.5
        scores["evidence_anchoring"] = ev_score
        
        # Actionability score (0-1)
        act_score = 1.0 if validation_results["actionability"]["valid"] else 0.5
        scores["actionability"] = act_score
        
        # Structure completeness (0-1)
        struct_score = 1.0 if validation_results["structure_completeness"]["valid"] else 0.5
        scores["structure_completeness"] = struct_score
        
        # Interpretation check (0-1)
        interp_score = 1.0 if validation_results["interpretation_check"]["valid"] else 0.5
        scores["interpretation_check"] = interp_score
        
        # Overall score (weighted average)
        overall = (
            ev_score * 0.3 +
            act_score * 0.3 +
            struct_score * 0.2 +
            interp_score * 0.2
        )
        scores["overall"] = overall
        
        return scores
