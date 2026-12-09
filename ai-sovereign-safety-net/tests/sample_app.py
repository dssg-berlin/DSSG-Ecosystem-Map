# Test 1: No personal data
logger.info("Application started")

# Test 2: Unmasked email
logger.info(f"User email: {user.email}")

# Test 3: Unmasked phone number
logger.warning(f"Phone: {user.phone_number}")

# Test 4: Technical information
logger.info(f"Response time: {response_time}")

# Test 5: Masked information
logger.info("Email: [REDACTED]")

# Test 6: Unmasked full name
logger.info(f"Customer: {user.full_name}")
