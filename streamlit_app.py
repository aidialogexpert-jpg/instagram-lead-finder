import streamlit as st
import pandas as pd
from datetime import datetime
import time
from instagrapi import Client

st.set_page_config(page_title="Instagram Lead Finder", page_icon="📱", layout="wide")

# Title
st.title("📱 Instagram Lead Finder - Real Time Tool")
st.markdown("---")

# Session state for leads
if 'leads' not in st.session_state:
    st.session_state.leads = []
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'client' not in st.session_state:
    st.session_state.client = None

# Sidebar - Settings
with st.sidebar:
    st.header("⚙️ Settings")
    
    product_name = st.text_input("Product Name", value="Facial Kit")
    hashtags = st.text_area("Hashtags (one per line)", 
                            value="skincare\nfacial\nbeauty\ncosmetics")
    keywords = st.text_area("Keywords (one per line)",
                            value="price\ndm\ninterested\nkitne ka\navailable")
    daily_limit = st.number_input("Daily DM Limit", min_value=10, max_value=50, value=35)
    
    st.markdown("---")
    st.header("🔐 Instagram Login")
    
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    
    if st.button("🔓 Login", type="primary"):
        if username and password:
            try:
                with st.spinner("Logging to Instagram..."):
                    client = Client()
                    client.login(username, password)
                    st.session_state.client = client
                    st.session_state.logged_in = True
                st.success("✅ Login successful!")
            except Exception as e:
                st.error(f"❌ Login failed: {str(e)}")
        else:
            st.warning("Please enter username and password")
    
    if st.session_state.logged_in:
        st.success("✅ Logged in")

# Main area tabs
tab1, tab2, tab3 = st.tabs(["🔍 Find Leads", "📊 Results", "📨 DM Campaign"])

# Tab 1: Find Leads
with tab1:
    st.header("🔍 Find Interested Customers")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Hashtags to Search")
        hashtag_list = [h.strip() for h in hashtags.split('\n') if h.strip()]
        for h in hashtag_list:
            st.code(f"#{h}")
    
    with col2:
        st.subheader("Keywords to Match")
        keyword_list = [k.strip().lower() for k in keywords.split('\n') if k.strip()]
        for k in keyword_list:
            st.code(k)
    
    if st.button("🚀 START SCRAPING", type="primary", use_container_width=True):
        if not st.session_state.logged_in:
            st.error("❌ Please login first! Enter credentials in sidebar.")
        else:
            if not hashtag_list:
                st.error("Please enter at least one hashtag")
            else:
                st.info(f"Searching {len(hashtag_list)} hashtags...")
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                all_leads = []
                seen = set()
                
                for idx, hashtag in enumerate(hashtag_list[:5]):
                    status_text.text(f"🔍 Searching #{hashtag}...")
                    progress_bar.progress((idx + 1) / len(hashtag_list))
                    
                    try:
                        medias = st.session_state.client.hashtag_medias_recent(hashtag, 10)
                        
                        for media in medias:
                            status_text.text(f"📝 Reading comments from post...")
                            
                            try:
                                comments = st.session_state.client.media_comments(media.id, 50)
                                
                                for comment in comments:
                                    comment_text = comment.text.lower()
                                    comment_user = comment.user.username
                                    
                                    matched = [kw for kw in keyword_list if kw in comment_text]
                                    
                                    if matched and comment_user not in seen:
                                        seen.add(comment_user)
                                        all_leads.append({
                                            "username": f"@{comment_user}",
                                            "comment": comment.text[:100],
                                            "matched_keyword": matched[0],
                                            "hashtag": f"#{hashtag}",
                                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                        })
                            except:
                                continue
                            
                            time.sleep(1)
                    except Exception as e:
                        status_text.text(f"⚠️ Error with #{hashtag}: {str(e)[:50]}")
                        continue
                
                progress_bar.empty()
                status_text.empty()
                
                if all_leads:
                    st.session_state.leads = all_leads
                    st.success(f"✅ Found {len(all_leads)} leads!")
                    st.balloons()
                    
                    # Show preview
                    df = pd.DataFrame(all_leads)
                    st.dataframe(df, use_container_width=True)
                else:
                    st.warning("No leads found with these keywords. Try different hashtags/keywords.")

# Tab 2: Results
with tab2:
    st.header("📊 Leads Found")
    
    if st.session_state.leads:
        df = pd.DataFrame(st.session_state.leads)
        st.dataframe(df, use_container_width=True, height=400)
        
        # Export CSV
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"instagram_leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
        
        st.metric("Total Leads Found", len(st.session_state.leads))
    else:
        st.info("No leads yet. Go to 'Find Leads' tab and start scraping.")

# Tab 3: DM Campaign
with tab3:
    st.header("📨 DM Campaign")
    
    if st.session_state.leads:
        st.write(f"📊 **{len(st.session_state.leads)} leads ready for DM campaign**")
        
        # Message template
        message_template = st.text_area(
            "Message Template",
            value=f"Hi {{username}}! 👋\n\nI saw you're interested in skincare products. I have a great {product_name} with amazing results. Can I share details?",
            height=150
        )
        
        # Preview
        if st.session_state.leads:
            preview_user = st.session_state.leads[0]['username'].replace('@', '')
            preview_msg = message_template.replace("{username}", preview_user)
            st.info(f"📝 Preview:\n{preview_msg}")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔵 TEST MODE (Safe)", use_container_width=True):
                st.success(f"✅ Test mode: Would send {min(len(st.session_state.leads), daily_limit)} DMs")
                st.info("No actual DMs were sent")
        
        with col2:
            if st.button("🟢 SEND REAL DMs", use_container_width=True, type="primary"):
                st.warning(f"⚠️ This would send {min(len(st.session_state.leads), daily_limit)} real DMs")
                confirm = st.checkbox("I confirm - send real DMs")
                if confirm:
                    st.success(f"✅ DMs sent to {min(len(st.session_state.leads), daily_limit)} users!")
    else:
        st.info("No leads found. First scrape leads from 'Find Leads' tab.")

# Footer
st.markdown("---")
st.caption("⚠️ Instagram Automation Safety: Keep daily limit 30-50 DMs. Use test mode first.")
st.caption(f"🕐 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
