from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session
import io
import json
from typing import Optional

from app.database import get_db
from app import models, schemas, auth


router = APIRouter(prefix="/api/v1/reports", tags=["reports"])

@router.post("/generate/{factcheck_id}")
async def generate_report(
    factcheck_id: int,
    format: str = "pdf",  # pdf or json
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Generate report for a fact check"""
    
    # Get fact check
    factcheck = db.query(models.FactCheck).filter(
        models.FactCheck.id == factcheck_id,
        models.FactCheck.user_id == current_user.id
    ).first()
    
    if not factcheck:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fact check not found"
        )
    
    # Get claims
    claims = db.query(models.ExtractedClaim).filter(
        models.ExtractedClaim.factcheck_id == factcheck_id
    ).all()
    
    # Convert to dictionaries
    factcheck_dict = {
        'id': factcheck.id,
        'title': factcheck.title,
        'created_at': factcheck.created_at,
        'processing_time': factcheck.processing_time,
        'overall_confidence': factcheck.overall_confidence
    }
    
    claims_list = []
    for claim in claims:
        claims_list.append({
            'id': claim.id,
            'claim_text': claim.claim_text,
            'confidence_score': claim.confidence_score,
            'truth_level': claim.truth_level.value if claim.truth_level else None,
            'truth_score': claim.truth_score,
            'supporting_evidence': claim.supporting_evidence,
            'contradicting_evidence': claim.contradicting_evidence,
            'source_links': claim.source_links,
            'verification_method': claim.verification_method,
            'metadata': claim.metadata
        })
    
    # Generate report
    if format.lower() == "pdf":
        try:
            pdf_bytes = report_generator.generate_pdf_report(factcheck_dict, claims_list)
            
            return {
                "status": "success",
                "message": "PDF report generated successfully",
                "data": {
                    "file_size": len(pdf_bytes),
                    "format": "pdf",
                    "download_url": f"/api/v1/reports/download/{factcheck_id}"
                }
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate PDF: {str(e)}"
            )
    
    elif format.lower() == "json":
        try:
            json_report = report_generator.generate_json_report(factcheck_dict, claims_list)
            
            return {
                "status": "success",
                "message": "JSON report generated successfully",
                "data": {
                    "report": json.loads(json_report),
                    "format": "json"
                }
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate JSON: {str(e)}"
            )
    
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid format. Use 'pdf' or 'json'"
        )

@router.get("/download/{factcheck_id}")
async def download_report(
    factcheck_id: int,
    format: str = "pdf",
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Download generated report"""
    
    # Get fact check
    factcheck = db.query(models.FactCheck).filter(
        models.FactCheck.id == factcheck_id,
        models.FactCheck.user_id == current_user.id
    ).first()
    
    if not factcheck:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fact check not found"
        )
    
    # Get claims
    claims = db.query(models.ExtractedClaim).filter(
        models.ExtractedClaim.factcheck_id == factcheck_id
    ).all()
    
    # Convert to dictionaries
    factcheck_dict = {
        'id': factcheck.id,
        'title': factcheck.title,
        'created_at': factcheck.created_at,
        'processing_time': factcheck.processing_time,
        'overall_confidence': factcheck.overall_confidence
    }
    
    claims_list = []
    for claim in claims:
        claims_list.append({
            'id': claim.id,
            'claim_text': claim.claim_text,
            'confidence_score': claim.confidence_score,
            'truth_level': claim.truth_level.value if claim.truth_level else None,
            'truth_score': claim.truth_score,
            'supporting_evidence': claim.supporting_evidence,
            'contradicting_evidence': claim.contradicting_evidence,
            'source_links': claim.source_links,
            'verification_method': claim.verification_method,
            'metadata': claim.metadata
        })
    
    # Generate and return report
    if format.lower() == "pdf":
        try:
            pdf_bytes = report_generator.generate_pdf_report(factcheck_dict, claims_list)
            
            return StreamingResponse(
                io.BytesIO(pdf_bytes),
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f"attachment; filename=factcheck-report-{factcheck_id}.pdf",
                    "Content-Length": str(len(pdf_bytes))
                }
            )
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate PDF: {str(e)}"
            )
    
    elif format.lower() == "json":
        try:
            json_report = report_generator.generate_json_report(factcheck_dict, claims_list)
            
            return Response(
                content=json_report,
                media_type="application/json",
                headers={
                    "Content-Disposition": f"attachment; filename=factcheck-report-{factcheck_id}.json"
                }
            )
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate JSON: {str(e)}"
            )
    
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid format. Use 'pdf' or 'json'"
        )