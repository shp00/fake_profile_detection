
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
import requests
import instaloader

@csrf_exempt
def detect_profile(request):
    L = instaloader.Instaloader()

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip().lstrip("@")
        print("Username received:", username)

        if not username:
            return render(request, "instagram/detect.html", {
                "error": "Please enter an Instagram username."
            })

        try:
            profile = instaloader.Profile.from_username(L.context, username)
        except Exception as e:
            err = str(e)
            if "404" in err or "401" in err or "login" in err.lower() or "JSON Query" in err:
                message = (
                    f"Instagram blocked anonymous lookup for @{username}. "
                    "This is a limitation of Instagram’s public web API, not a crash in the app. "
                    "Try again later, or use a different username."
                )
            else:
                message = f"Could not retrieve profile data for @{username}: {err}"
            return render(request, "instagram/detect.html", {"error": message})

        # Extract profile data (Instagram may omit counts for anonymous requests)
        full_name = profile.full_name or ""
        bio = profile.biography or ""
        followers = int(profile.followers or 0)
        following = int(profile.followees or 0)
        posts = int(profile.mediacount or 0)
        profile_pic = bool(profile.profile_pic_url)
        ip_address = request.POST.get("ip_address")  # Optional IP input

        # Detection logic
        reasons_fake = []
        reasons_real = []
        score = 0

        if posts == 0:
            reasons_fake.append("No posts at all — suspicious inactivity.")
        elif posts < 5:
            reasons_fake.append("Very few posts — could be inactive or fake.")
        else:
            reasons_real.append("Active posting — feels real.")
            score += 1

        if followers == 0 or following / (followers + 1) > 2:
            reasons_fake.append("Unusual follower-following ratio.")
        else:
            reasons_real.append("Decent follower count — feels organic.")
            score += 1

        if profile_pic:
            reasons_real.append("Profile picture present — looks personal.")
            score += 1
        else:
            reasons_fake.append("Missing profile picture.")

        if len(bio.strip()) < 10:
            reasons_fake.append("Very short or empty bio.")
        else:
            reasons_real.append("Bio looks real — effort put into the profile.")
            score += 1

        if full_name.strip():
            reasons_real.append("Full name provided — not hiding identity.")
            score += 1
        else:
            reasons_fake.append("No full name — could be suspicious.")

        # Final verdict logic
        profile_type = "Fake"
        if score == 5:
            profile_type = "Genuine"
        elif score >= 3:
            profile_type = "Suspicious but Chill"

        # Optional IP-based location data
        geo_data = None
        if ip_address:
            try:
                response = requests.get(f"https://ipinfo.io/{ip_address}/json")
                if response.status_code == 200:
                    data = response.json()
                    location = f"{data.get('city', '')}, {data.get('region', '')}, {data.get('country', '')}"
                    geo_data = {
                        "ip": ip_address,
                        "location": location
                    }
            except:
                geo_data = None

        # Final context values
        profile_info = {
            "username": username,
            "full_name": full_name,
            "bio": bio,
            "followers": followers,
            "following": following,
            "posts": posts
        }

        vibe_score = {
            "score": score * 20,  # Convert score (0–5) into percentage for visual bar
            "reasons": reasons_real if score >= 3 else reasons_fake
        }

        return render(request, "instagram/detect.html", {
            "profile": profile_info,
            "vibe_score": vibe_score,
            "profile_type": profile_type,
            "geo": geo_data
        })

    return render(request, "instagram/home.html")

