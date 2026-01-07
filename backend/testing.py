import os
os.environ['GNEWS_API_KEY'] = 'cf7ab4526cce19d034766da21e61bbfd'
os.environ['GOOGLE_FACTCHECK_API_KEY'] = 'AIzaSyBClWk-IET5z2b1iIoeThYhCvNRWODAB64'

print("🎯 TESTING FACT VERIFICATION PIPELINE")
print("=" * 50)

from app.services.fact_verification_pipeline import smart_fact_verification_pipeline

# Just 3 important claims
test_claims = [
    "Pakistan won the 1992 Cricket World Cup",
    "COVID-19 is caused by a virus",
    "Aliens landed in New York yesterday"
]

for i, claim in enumerate(test_claims, 1):
    print(f"\n{i}. CLAIM: {claim}")
    print("-" * 50)
    
    try:
        result = smart_fact_verification_pipeline.verify_claim(claim)
        
        # Show results clearly
        confidence = result.get('confidence', 0)
        truth_level = result.get('truth_level', 'unknown')
        services = result.get('services_used', [])
        
        print(f"   Result: {truth_level.upper()}")
        print(f"   Confidence: {confidence:.1%}")
        print(f"   Services used: {len(services)} services")
        
        # List each service
        for service in services:
            print(f"     • {service}")
        
        # Show evidence if any
        if result.get('evidence_count', 0) > 0:
            print(f"   Evidence found: {result['evidence_count']} items")
        else:
            print(f"   No evidence found")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")

print("\n" + "=" * 50)
print("✅ PIPELINE TEST COMPLETE")