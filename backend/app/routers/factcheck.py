from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import time
import logging
import json

from app.database import get_db
from app import models, schemas, auth
from app.services.text_processor import text_processor
from app.services.url_fetcher import url_fetcher
from app.services.claim_verifier import claim_verifier
from app.config import get_settings

router = APIRouter(prefix="/api/v1/factcheck", tags=["fact-check"])
logger = logging.getLogger(__name__)
settings = get_settings()

# ✅ CORS PREFLIGHT FIX (IMPORTANT)
@router.options("/{path:path}")
async def options_handler(path: str, request: Request):
    return Response(status_code=200)

def process_factcheck_in_background(factcheck_id: int, db: Session):
    """Background task to process fact check with real verification"""
    try:
        # Get the fact check
        factcheck = db.query(models.FactCheck).filter(models.FactCheck.id == factcheck_id).first()
        if not factcheck:
            logger.error(f"❌ FactCheck {factcheck_id} not found")
            return
        
        # Update status
        factcheck.status = models.VerificationStatus.PROCESSING
        factcheck.started_at = datetime.utcnow()
        db.commit()
        
        start_time = time.time()
        logger.info(f"🚀 Starting REAL verification for FactCheck {factcheck_id}")
        
        # Extract text from URL if provided
        content_to_process = factcheck.input_text
        
        # Handle URL content extraction
        if factcheck.input_url:
            try:
                logger.info(f"🌐 Fetching URL: {factcheck.input_url}")
                url_content = url_fetcher.fetch_url_content(factcheck.input_url)
                if url_content:
                    # Use URL content as primary text
                    content_to_process = url_content["content"]
                    
                    # Update factcheck with URL metadata
                    if url_content.get("title") and not factcheck.title:
                        factcheck.title = url_content["title"]
                    
                    # Store URL metadata
                    if not factcheck.input_text or len(factcheck.input_text.strip()) < 50:
                        # If input_text is minimal, use URL content
                        factcheck.input_text = f"URL Content from {factcheck.input_url}"
                    
                    db.commit()
                    logger.info(f"✅ URL content fetched: {len(content_to_process)} chars")
                    logger.info(f"✅ URL title: {url_content.get('title', 'No title')}")
                else:
                    logger.warning(f"⚠️ Could not fetch content from URL: {factcheck.input_url}")
                    # Fall back to any existing text
                    if not content_to_process or len(content_to_process.strip()) < 50:
                        content_to_process = f"Article from {factcheck.input_url}"
            except Exception as e:
                logger.warning(f"⚠️ Error fetching URL: {e}")
                # Continue with any existing text
                if not content_to_process:
                    content_to_process = f"Could not fetch URL content: {factcheck.input_url}"
        
        # Process any text length
        if not content_to_process or len(content_to_process.strip()) == 0:
            factcheck.status = models.VerificationStatus.FAILED
            factcheck.error_message = "No content to analyze"
            db.commit()
            logger.warning(f"⚠️ No content: {factcheck_id}")
            return
        
        # Process text to extract claims
        logger.info(f"🔧 Extracting claims from {len(content_to_process)} characters")
        extracted_claims = text_processor.process_text(content_to_process, max_claims=10)
        
        if not extracted_claims:
            factcheck.status = models.VerificationStatus.COMPLETED
            factcheck.error_message = "No factual claims could be extracted"
            factcheck.completed_at = datetime.utcnow()
            db.commit()
            logger.warning(f"⚠️ No claims extracted: {factcheck_id}")
            return
        
        logger.info(f"✅ Extracted {len(extracted_claims)} claims")
        
        # DEBUG: Log extracted claims
        for i, claim in enumerate(extracted_claims):
            logger.info(f"📝 Claim {i+1}: {claim.get('text', '')[:100]}...")
        
        # Use the claim verifier which now uses the pipeline
        logger.info("🔍 Starting verification with multi-source pipeline...")
        verified_claims = claim_verifier.verify_claims_batch(extracted_claims)
        
        logger.info(f"✅ Got {len(verified_claims)} verified claims from pipeline")
        
        # DEBUG: Log verified claims
        for i, claim in enumerate(verified_claims):
            logger.info(f"🔍 Verified Claim {i+1}:")
            logger.info(f"   Text: {claim.get('text', '')[:100]}...")
            logger.info(f"   Truth level: {claim.get('truth_level', 'N/A')}")
            logger.info(f"   Confidence: {claim.get('confidence', 'N/A')}")
            logger.info(f"   Services used: {claim.get('services_used', [])}")
        
        # Save verified claims to database
        claim_success_count = 0
        overall_confidence_scores = []
        
        for claim_data in verified_claims:
         try:
            # Map pipeline truth_level to database enum (FIXED)
            truth_level_map = {
                'true': models.ClaimTruthLevel.TRUE,
                'probably_true': models.ClaimTruthLevel.PROBABLY_TRUE,
                'mixed': models.ClaimTruthLevel.MIXED,
                'partly_true': models.ClaimTruthLevel.PARTLY_TRUE,
                'false': models.ClaimTruthLevel.FALSE,
                'probably_false': models.ClaimTruthLevel.PROBABLY_FALSE,
                'likely_false': models.ClaimTruthLevel.LIKELY_FALSE,
                'unverified': models.ClaimTruthLevel.UNVERIFIED
            }
            
            pipeline_truth = claim_data.get('truth_level', 'unverified').lower()
            
            # Convert pipeline truth level to database format
            # Handle both old and new formats
            if pipeline_truth == 'probablytrue':
                pipeline_truth = 'probably_true'
            elif pipeline_truth == 'partlytrue':
                pipeline_truth = 'partly_true'
            elif pipeline_truth == 'probablyfalse':
                pipeline_truth = 'probably_false'
            elif pipeline_truth == 'likelyfalse':
                pipeline_truth = 'likely_false'
            
            db_truth_level = truth_level_map.get(pipeline_truth, models.ClaimTruthLevel.UNVERIFIED)
            
            # Prepare metadata
            metadata = claim_data.get('metadata', {})
            if claim_data.get('claim_type'):
                metadata['claim_type'] = claim_data['claim_type']
            if claim_data.get('services_used'):
                metadata['services_used'] = claim_data['services_used']
            if claim_data.get('suspicion_score') is not None:
                metadata['suspicion_score'] = claim_data['suspicion_score']
            
            # Add URL source to metadata
            if factcheck.input_url:
                metadata['url_source'] = factcheck.input_url
            
            # Prepare supporting evidence
            supporting_evidence = []
            if claim_data.get('evidence_samples'):
                for evidence in claim_data['evidence_samples']:
                    if isinstance(evidence, str):
                        supporting_evidence.append(evidence)
                    elif isinstance(evidence, dict):
                        # Extract text from evidence object
                        evidence_text = evidence.get('text') or evidence.get('title') or evidence.get('snippet') or str(evidence)
                        supporting_evidence.append(evidence_text[:200])  # Limit length
            elif claim_data.get('evidence'):
                for evidence in claim_data['evidence']:
                    if isinstance(evidence, str):
                        supporting_evidence.append(evidence)
                    elif isinstance(evidence, dict):
                        evidence_text = evidence.get('text') or evidence.get('title') or str(evidence)
                        supporting_evidence.append(evidence_text[:200])
            
            # Prepare source links
            source_links = []
            if claim_data.get('evidence_samples'):
                for evidence in claim_data['evidence_samples']:
                    if isinstance(evidence, dict) and evidence.get('url'):
                        source_links.append(evidence['url'])
            
            # Add original URL as source link
            if factcheck.input_url:
                source_links.append(factcheck.input_url)
            
            # Create the database claim object
            db_claim = models.ExtractedClaim(
                factcheck_id=factcheck.id,
                claim_text=claim_data.get('text', '')[:4000],
                confidence_score=claim_data.get('confidence_score'),
                claim_context=claim_data.get('context', ''),
                truth_level=db_truth_level,
                truth_score=claim_data.get('confidence'),
                supporting_evidence=supporting_evidence,
                contradicting_evidence=None,
                source_links=source_links,  # Store URLs separately
                verification_method='multi_source_pipeline',
                claim_metadata=metadata,
                processed_at=datetime.utcnow()
            )
            
            db.add(db_claim)
            db.flush()  # Flush to get any database errors
            claim_success_count += 1
            
            if claim_data.get('confidence'):
                overall_confidence_scores.append(claim_data['confidence'])
            
            logger.info(f"💾 Saved claim {claim_success_count}: {db_truth_level.value} ({claim_data.get('confidence', 0):.2f})")
            
         except Exception as e:
            logger.error(f"❌ Error saving claim: {e}", exc_info=True)
            logger.error(f"   Claim data: {claim_data}")
            continue
        
        # Calculate overall confidence
        if overall_confidence_scores:
            factcheck.overall_confidence = sum(overall_confidence_scores) / len(overall_confidence_scores)
            logger.info(f"📊 Average confidence: {factcheck.overall_confidence:.2f}")
        
        # Update completion status
        factcheck.status = models.VerificationStatus.COMPLETED
        factcheck.completed_at = datetime.utcnow()
        factcheck.processing_time = time.time() - start_time
        
        db.commit()
        
        logger.info(f"✅ FactCheck {factcheck_id} completed in {factcheck.processing_time:.1f}s")
        logger.info(f"✅ Saved {claim_success_count}/{len(verified_claims)} claims")
        
        # If no claims were saved but we had verified claims, add at least one
        if claim_success_count == 0 and len(verified_claims) > 0:
            logger.warning("⚠️ No claims saved! Creating fallback claim...")
            fallback_claim = verified_claims[0]
            
            fallback_db_claim = models.ExtractedClaim(
                factcheck_id=factcheck.id,
                claim_text=fallback_claim.get('text', 'Content processed')[:4000],
                confidence_score=0.5,
                truth_level=models.ClaimTruthLevel.UNVERIFIED,
                truth_score=0.5,
                verification_method='fallback_pipeline',
                claim_metadata={'fallback': True, 'reason': 'No claims could be saved', 'url_source': factcheck.input_url},
                processed_at=datetime.utcnow()
            )
            
            db.add(fallback_db_claim)
            db.commit()
            logger.info("💾 Created fallback claim")
        
    except Exception as e:
        logger.error(f"❌ Error processing FactCheck {factcheck_id}: {e}", exc_info=True)
        
        factcheck = db.query(models.FactCheck).filter(models.FactCheck.id == factcheck_id).first()
        if factcheck:
            factcheck.status = models.VerificationStatus.FAILED
            factcheck.error_message = str(e)[:500]
            db.commit()

@router.post("/submit", response_model=schemas.FactCheckSubmitResponse)
async def submit_factcheck(
    factcheck_data: schemas.FactCheckCreate,
    background_tasks: BackgroundTasks,
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    logger.info(f"📥 Received factcheck submission from user {current_user.id}")
    logger.info(f"📥 Data: title={factcheck_data.title}, url={factcheck_data.input_url}, text_length={len(factcheck_data.input_text or '')}")
    
    # Create factcheck record
    db_factcheck = models.FactCheck(
        user_id=current_user.id,
        title=factcheck_data.title,
        input_text=factcheck_data.input_text or "",
        input_url=factcheck_data.input_url,
        source_type=factcheck_data.source_type or "article",
        status=models.VerificationStatus.PENDING
    )
    
    db.add(db_factcheck)
    db.commit()
    db.refresh(db_factcheck)
    
    # Start background processing
    background_tasks.add_task(
        process_factcheck_in_background,
        db_factcheck.id,
        db
    )
    
    logger.info(f"✅ FactCheck {db_factcheck.id} created and queued for processing")
    
    return schemas.FactCheckSubmitResponse(
        message="Fact check submitted successfully. Processing will start shortly.",
        data={
            "factcheck_id": db_factcheck.id,
            "status": db_factcheck.status.value,
            "estimated_time": "10-30 seconds",
            "input_type": "url" if factcheck_data.input_url else "text"
        }
    )

# Update the get_factcheck_results function
@router.get("/results/{factcheck_id}")
async def get_factcheck_results(
    factcheck_id: int,
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"📤 Getting results for factcheck {factcheck_id} for user {current_user.id}")
        
        factcheck = db.query(models.FactCheck).filter(
            models.FactCheck.id == factcheck_id,
            models.FactCheck.user_id == current_user.id
        ).first()

        if not factcheck:
            logger.error(f"❌ FactCheck {factcheck_id} not found for user {current_user.id}")
            raise HTTPException(status_code=404, detail="Fact check not found")

        claims = db.query(models.ExtractedClaim).filter(
            models.ExtractedClaim.factcheck_id == factcheck_id
        ).all()

        logger.info(f"📊 Found {len(claims)} claims for factcheck {factcheck_id}")
        
        extracted_claims = []
        for c in claims:
            # FIX: Use claim_metadata instead of metadata
            metadata = c.claim_metadata or {}
            logger.info(f"Processing claim {c.id}: truth_level={c.truth_level}, truth_score={c.truth_score}")
            
            claim_data = {
                "id": c.id,
                "claim_text": c.claim_text,
                "confidence_score": float(c.confidence_score) if c.confidence_score else None,
                "truth_level": c.truth_level.value if c.truth_level else None,
                "truth_score": c.truth_score,
                "supporting_evidence": c.supporting_evidence or [],
                "contradicting_evidence": c.contradicting_evidence or [],
                "source_links": c.source_links or [],
                "verification_method": c.verification_method,
                "metadata": metadata,
                # Pipeline-specific fields
                "claim_type": metadata.get('claim_type'),
                "evidence_count": len(c.supporting_evidence) if c.supporting_evidence else 0,
                "evidence_samples": c.supporting_evidence or [],
                "services_used": metadata.get('services_used', []),
                "suspicion_score": metadata.get('suspicion_score'),
                "processed_at": c.processed_at.isoformat() if c.processed_at else None
            }
            
            # Ensure all required fields exist
            for field in ['services_used', 'evidence_samples']:
                if field not in claim_data or claim_data[field] is None:
                    claim_data[field] = []
            
            extracted_claims.append(claim_data)

        # Debug log
        logger.info(f"✅ Returning factcheck data for {factcheck_id}: {len(extracted_claims)} claims")
        
        response_data = {
            "status": "success",
            "data": {
                "id": factcheck.id,
                "title": factcheck.title,
                "status": factcheck.status.value,
                "overall_confidence": float(factcheck.overall_confidence) if factcheck.overall_confidence else None,
                "processing_time": float(factcheck.processing_time) if factcheck.processing_time else None,
                "created_at": factcheck.created_at.isoformat() if factcheck.created_at else None,
                "completed_at": factcheck.completed_at.isoformat() if factcheck.completed_at else None,
                "extracted_claims": extracted_claims
            }
        }
        
        return response_data
        
    except Exception as e:
        logger.error(f"❌ Error in get_factcheck_results: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching results: {str(e)}"
        )

@router.get("/debug/{factcheck_id}")
async def debug_factcheck(
    factcheck_id: int,
    db: Session = Depends(get_db)
):
    """Debug endpoint to check factcheck data"""
    factcheck = db.query(models.FactCheck).filter(
        models.FactCheck.id == factcheck_id
    ).first()

    if not factcheck:
        return {"error": "FactCheck not found"}
    
    claims = db.query(models.ExtractedClaim).filter(
        models.ExtractedClaim.factcheck_id == factcheck_id
    ).all()
    
    # Log all data for debugging
    logger.info(f"🔍 Debugging FactCheck {factcheck_id}:")
    logger.info(f"  Status: {factcheck.status}")
    logger.info(f"  Claims count: {len(claims)}")
    logger.info(f"  Overall confidence: {factcheck.overall_confidence}")
    
    for i, claim in enumerate(claims):
        logger.info(f"  Claim {i+1}:")
        logger.info(f"    Text: {claim.claim_text[:100]}...")
        logger.info(f"    Truth level: {claim.truth_level}")
        logger.info(f"    Truth score: {claim.truth_score}")
        logger.info(f"    Services used: {claim.metadata.get('services_used') if claim.metadata else 'None'}")
    
    return {
        "id": factcheck.id,
        "status": factcheck.status.value,
        "claims_count": len(claims),
        "overall_confidence": factcheck.overall_confidence,
        "claims": [
            {
                "id": c.id,
                "text": c.claim_text,
                "truth_level": c.truth_level.value if c.truth_level else None,
                "truth_score": c.truth_score,
                "services_used": c.metadata.get('services_used') if c.metadata else [],
                "metadata": c.metadata
            }
            for c in claims
        ]
    }

@router.get("/history", response_model=schemas.FactCheckListResponse)
async def get_factcheck_history(
    skip: int = 0,
    limit: int = 10,
    status: Optional[str] = None,
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's fact check history"""
    
    query = db.query(models.FactCheck).filter(
        models.FactCheck.user_id == current_user.id
    ).order_by(models.FactCheck.created_at.desc())
    
    # Filter by status if provided
    if status:
        query = query.filter(models.FactCheck.status == status)
    
    total = query.count()
    factchecks = query.offset(skip).limit(limit).all()
    
    # Get claims for each factcheck
    factchecks_with_claims = []
    for fc in factchecks:
        # Convert ORM model to dict and add claims count
        fc_dict = {
            "id": fc.id,
            "user_id": fc.user_id,
            "title": fc.title,
            "input_text": fc.input_text,
            "input_url": fc.input_url,
            "source_type": fc.source_type,
            "status": fc.status.value,
            "error_message": fc.error_message,
            "overall_confidence": fc.overall_confidence,
            "processing_time": fc.processing_time,
            "created_at": fc.created_at,
            "started_at": fc.started_at,
            "completed_at": fc.completed_at,
            "extracted_claims": []  # We'll populate if needed
        }
        
        # Get claims count
        claims_count = db.query(models.ExtractedClaim).filter(
            models.ExtractedClaim.factcheck_id == fc.id
        ).count()
        
        fc_dict["claims_count"] = claims_count
        factchecks_with_claims.append(fc_dict)
    
    return schemas.FactCheckListResponse(
        message="Fact check history retrieved successfully",
        data={
            "factchecks": factchecks_with_claims,
            "total": total,
            "page": (skip // limit) + 1,
            "per_page": limit,
            "total_pages": (total + limit - 1) // limit
        }
    )

@router.get("/status/{factcheck_id}")
async def get_factcheck_status(
    factcheck_id: int,
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    factcheck = db.query(models.FactCheck).filter(
        models.FactCheck.id == factcheck_id,
        models.FactCheck.user_id == current_user.id
    ).first()
    
    if not factcheck:
        raise HTTPException(status_code=404, detail="Fact check not found")
    
    return {
        "status": "success",
        "data": {
            "id": factcheck.id,
            "status": factcheck.status.value,
            "created_at": factcheck.created_at,
            "started_at": factcheck.started_at,
            "completed_at": factcheck.completed_at,
            "processing_time": factcheck.processing_time,
            "error_message": factcheck.error_message
        }
    }

@router.post("/test/create-sample")
async def create_sample_data(
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    from app.utils.test_data import create_test_factchecks
    
    if not settings.debug:
        raise HTTPException(status_code=403, detail="Debug mode only")
    
    count = create_test_factchecks(db, current_user.id, count=3)
    
    return {
        "status": "success",
        "message": f"Created {count} sample fact checks",
        "data": {"count": count}
    }

@router.get("/health/nlp")
async def nlp_health_check():
    """Check NLP services health"""
    try:
        from app.services.nlp_enhancer import enhanced_processor
        
        return {
            "status": "success",
            "data": {
                "nlp_processor": "healthy",
                "models_loaded": {
                    "spacy_sm": enhanced_processor.nlp_sm is not None,
                    "spacy_md": enhanced_processor.nlp_md is not None,
                    "sentence_transformer": enhanced_processor.sentence_model is not None
                }
            }
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"NLP health check failed: {str(e)}"
        }

@router.get("/api-status")
async def get_api_status():
    """Check status of external APIs"""
    from app.services.google_factcheck_service import google_factcheck_service
    from app.services.similarity_scorer import similarity_scorer
    from app.services.wikipedia_service import wikipedia_service
    
    return {
        "status": "success",
        "data": {
            "google_factcheck": {
                "available": google_factcheck_service.is_available(),
                "has_api_key": bool(google_factcheck_service.api_key)
            },
            "wikipedia": {
                "available": True,
                "rate_limited": True
            },
            "similarity_scorer": {
                "available": similarity_scorer.model is not None
            }
        }
    }

@router.get("/verification-details/{factcheck_id}")
async def get_verification_details(
    factcheck_id: int,
    current_user: models.User = Depends(auth.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get verification details for a fact check"""
    from app.services.google_factcheck_service import google_factcheck_service
    
    # Verify user owns this fact check
    factcheck = db.query(models.FactCheck).filter(
        models.FactCheck.id == factcheck_id,
        models.FactCheck.user_id == current_user.id
    ).first()
    
    if not factcheck:
        raise HTTPException(status_code=404, detail="Fact check not found")
    
    return {
        "status": "success",
        "data": {
            "google_factcheck": {
                "available": google_factcheck_service.is_available(),
                "has_api_key": bool(google_factcheck_service.api_key)
            },
            "wikipedia": {
                "available": True
            }
        }
    }