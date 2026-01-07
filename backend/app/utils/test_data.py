"""
Utility to generate test data for Phase 3 testing
"""
import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app import models

def create_test_factchecks(db: Session, user_id: int, count: int = 5):
    """Create test fact checks for development"""
    
    test_titles = [
        "Climate Change Impact Analysis",
        "COVID-19 Vaccine Effectiveness Study",
        "Artificial Intelligence Ethics Report",
        "Global Economic Trends 2024",
        "Renewable Energy Adoption Statistics",
        "Mental Health Awareness Research",
        "Space Exploration Advances",
        "Cybersecurity Threat Analysis",
        "Educational Technology Trends",
        "Healthcare Innovation Review"
    ]
    
    test_texts = [
        """Climate change is causing global temperatures to rise by approximately 1.1°C since pre-industrial times. 
        According to the IPCC, human activities are the main driver of this change. Sea levels have risen by about 20 centimeters 
        over the past century, and extreme weather events are becoming more frequent. Scientists agree that urgent action is needed 
        to reduce carbon emissions by at least 45% by 2030 to avoid the worst impacts.""",
        
        """COVID-19 vaccines have been shown to reduce the risk of severe illness by over 90%. Studies indicate that vaccinated 
        individuals are 5 times less likely to get infected and 10 times less likely to be hospitalized. The vaccines underwent 
        rigorous testing involving over 100,000 participants across multiple countries. As of 2024, more than 13 billion doses 
        have been administered worldwide.""",
        
        """Artificial intelligence is expected to contribute $15.7 trillion to the global economy by 2030. However, about 40% 
        of jobs may be affected by automation. Ethical AI development requires transparency, accountability, and fairness. 
        Research shows that diverse AI teams produce more ethical outcomes."""
    ]
    
    for i in range(min(count, len(test_titles))):
        factcheck = models.FactCheck(
            user_id=user_id,
            title=test_titles[i],
            input_text=test_texts[i % len(test_texts)],
            input_url=f"https://example.com/article-{i+1}",
            source_type=random.choice(["research_paper", "news_article", "report"]),
            status=models.VerificationStatus.COMPLETED,
            overall_confidence=random.uniform(0.7, 0.95),
            processing_time=random.uniform(5, 30),
            created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
            started_at=datetime.utcnow() - timedelta(days=random.randint(0, 30), minutes=random.randint(1, 60)),
            completed_at=datetime.utcnow() - timedelta(days=random.randint(0, 30), minutes=random.randint(2, 120))
        )
        
        db.add(factcheck)
        db.flush()  # Get the ID
        
        # Create some claims
        claim_count = random.randint(3, 8)
        for j in range(claim_count):
            claim = models.ExtractedClaim(
                factcheck_id=factcheck.id,
                claim_text=f"This is test claim {j+1} for {test_titles[i][:50]}...",
                confidence_score=random.uniform(0.6, 0.95),
                truth_level=random.choice(list(models.ClaimTruthLevel)),
                truth_score=random.uniform(0.3, 0.98),
                supporting_evidence=["Test supporting evidence 1", "Test evidence 2"],
                contradicting_evidence=["Test counter evidence"] if random.random() > 0.7 else None,
                source_links=[f"https://example.com/source{j+1}"],
                verification_method="test_verification",
                processed_at=datetime.utcnow()
            )
            db.add(claim)
    
    db.commit()
    return count