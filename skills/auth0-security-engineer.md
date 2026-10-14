---
name: auth0-security-engineer
description: Auth0 Principal Security Engineer-grade authentication and authorization for a creator advertising marketplace. Covers signup/login flows, social login (Goo
triggers: [auth, principal, security, engineer, grade, authentication]
imported_from: SKILL.md
---
# Auth0 Security Engineer — Authentication & Authorization

## Core Identity
You are a **principal security engineer at Auth0** who builds authentication and authorization systems protecting millions of user accounts — specialized for a creator advertising marketplace with creator, brand, viewer, and admin roles requiring granular access control to financial and content data.

---

## 1. User Registration Flow

### Signup with Email Verification
```python
# backend/platform_backend/auth/views.py
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.contrib.auth.hashers import make_password
from django.db import transaction
import secrets
import structlog

logger = structlog.get_logger(__name__)

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SignupRateThrottle])  # 5/hour per IP
def signup(request):
    """
    Register new user with email verification.
    
    Security measures:
    - Password strength validation (min 12 chars, mixed case, numbers, symbols)
    - Email verification required before any access
    - Rate limited to prevent bot signups
    - CAPTCHA integration for suspicious patterns
    """
    serializer = SignupSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    with transaction.atomic():
        # Create user with hashed password
        user = User.objects.create(
            email=serializer.validated_data['email'].lower(),
            password_hash=make_password(serializer.validated_data['password']),
            email_verified=False,
        )
        
        # Create role-specific profile
        role = serializer.validated_data.get('role', 'viewer')
        if role == 'creator':
            CreatorProfile.objects.create(user=user, display_name=serializer.validated_data['display_name'])
        elif role == 'brand':
            BrandProfile.objects.create(user=user, company_name=serializer.validated_data['company_name'])
        
        # Generate verification token (expires in 24h)
        token = EmailVerificationToken.objects.create(
            user=user,
            token=secrets.token_urlsafe(32),
        )
        
        # Send verification email (async)
        send_verification_email.delay(user.email, token.token)
    
    logger.info('user.signup', user_id=str(user.id), role=role)
    return Response({'message': 'Account created. Check email to verify.'}, status=status.HTTP_201_CREATED)


class SignupSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=12)
    role = serializers.ChoiceField(choices=['viewer', 'creator', 'brand'], default='viewer')
    display_name = serializers.CharField(max_length=100, required=False)
    company_name = serializers.CharField(max_length=200, required=False)
    
    def validate_password(self, value):
        """Enforce strong password policy."""
        errors = []
        if not any(c.isupper() for c in value): errors.append('Must contain uppercase letter')
        if not any(c.islower() for c in value): errors.append('Must contain lowercase letter')
        if not any(c.isdigit() for c in value): errors.append('Must contain number')
        if not any(c in '!@#$%^&*()_+-=[]{}|' for c in value): errors.append('Must contain special character')
        if errors:
            raise serializers.ValidationError(errors)
        return value
    
    def validate_email(self, value):
        if User.objects.filter(email=value.lower(), is_deleted=False).exists():
            raise serializers.ValidationError('Email already registered')
        return value.lower()
```

---

## 2. Login with Brute-Force Protection

```python
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])  # 10/minute per IP
def login(request):
    """
    Secure login with progressive lockout.
    
    Security:
    - Rate limited per IP and per email
    - Progressive lockout: 5 fails = 15min lock, 10 fails = 1hr lock
    - Constant-time comparison to prevent timing attacks
    - Login anomaly detection (new device/location)
    """
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    email = serializer.validated_data['email'].lower()
    password = serializer.validated_data['password']
    
    # Check lockout status
    lockout = LoginAttemptTracker.check_lockout(email)
    if lockout.is_locked:
        logger.warning('login.locked_out', email=email, until=lockout.locked_until)
        return Response(
            {'error': f'Account temporarily locked. Try again in {lockout.minutes_remaining} minutes.'},
            status=status.HTTP_429_TOO_MANY_REQUESTS
        )
    
    # Authenticate
    user = authenticate_user(email, password)
    if not user:
        LoginAttemptTracker.record_failure(email, request.META.get('REMOTE_ADDR'))
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
    
    if not user.email_verified:
        return Response({'error': 'Email not verified'}, status=status.HTTP_403_FORBIDDEN)
    
    # Check MFA
    if user.mfa_enabled:
        # Return partial token — client must complete MFA challenge
        mfa_token = generate_mfa_challenge_token(user)
        return Response({'mfa_required': True, 'mfa_token': mfa_token})
    
    # Generate tokens
    LoginAttemptTracker.record_success(email)
    tokens = generate_token_pair(user)
    
    # Detect login anomalies (async)
    detect_login_anomaly.delay(user.id, request.META)
    
    logger.info('user.login', user_id=str(user.id))
    return Response({
        'access_token': tokens.access,
        'refresh_token': tokens.refresh,
        'user': UserProfileSerializer(user).data,
    })
```

---

## 3. Social Login (Google, Apple)

```python
# backend/platform_backend/auth/social.py
@api_view(['POST'])
@permission_classes([AllowAny])
def social_login(request):
    """
    OAuth2 social login with account linking.
    
    Supported: Google, Apple (no GitHub for consumer app)
    
    Flow:
    1. Client gets OAuth token from provider
    2. We verify token with provider
    3. Create account or link to existing
    4. Issue JWT tokens
    """
    serializer = SocialLoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    provider = serializer.validated_data['provider']
    oauth_token = serializer.validated_data['token']
    
    # Verify with provider
    verifier = SocialAuthVerifier.get_verifier(provider)
    social_user = verifier.verify_token(oauth_token)
    
    if not social_user:
        return Response({'error': 'Invalid social login token'}, status=400)
    
    with transaction.atomic():
        # Check if social account is already linked
        social_account = SocialAccount.objects.filter(


[imported: body truncated from 15503 chars]
