import streamlit as st
from deploy_wordpress import WordPressDeploy

def main():
    st.title("WordPress一键部署UI")
    point_id = st.text_input("请输入端口ID（10000~20000）",value="18080")
    
    if point_id:
        try:
            point_id = int(point_id)
            check_point_id = True
        except:
            st.error("请输入正确的端口ID")
            check_point_id = False
            
        if check_point_id and point_id >= 10000 and point_id <= 20000:
            st.write(f"端口{point_id}格式正常")
            if not WordPressDeploy(point_id).check_available():
                st.write(f"端口{point_id}已存在")
                allow_deploy = False
            else:
                st.write(f"端口{point_id}可用")
                allow_deploy = True
                
            if allow_deploy:
                if st.button("一键部署"):
                    Deployment = WordPressDeploy(point_id)
                    result = Deployment.deploy()
                    if result["is_success"]:
                        st.success(f"部署成功，访问地址：{result['url']}")
                    else:
                        st.error(f"部署失败，访问地址：{result['url']}")
            else:
                st.write(f"端口{point_id}不可用")
        else:
            st.error("端口ID必须在10000-20000范围内")

if __name__ == "__main__":
    main()
