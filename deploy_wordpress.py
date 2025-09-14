import subprocess
import time
import requests
import json

class WordPressDeploy:
    def __init__(self, point_id):
        self.point_id = point_id

    def check_available(self):
        try:
            with open('point_id.json','r') as f:
                used_ports = json.load(f)
            if self.point_id in used_ports:
                return False  # 端口已被使用
            else:
                return True   # 端口可用
        except:
            with open('point_id.json','w') as f:
                json.dump([],f)
                return True   # 文件不存在，端口可用
    
    def deploy(self):
        print(f"🚀 开始部署WordPress到端口 {self.point_id}...")
        
        # 记录端口使用
        print("📝 记录端口使用情况...")
        try:
            with open('point_id.json','r') as f:
                used_ports = json.load(f)
        except:
            used_ports = []
        
        used_ports.append(self.point_id)
        with open('point_id.json','w') as f:
            json.dump(used_ports, f)
        print(f"✅ 端口 {self.point_id} 已记录")
        
        try:
            # 检查容器是否已存在
            print("🔍 检查现有容器...")
            check_wp = subprocess.run(['docker', 'ps', '-a', '--filter', f'name=wordpress-{self.point_id}', '--format', '{{.Names}}'], capture_output=True, text=True)
            check_mysql = subprocess.run(['docker', 'ps', '-a', '--filter', f'name=mysql-{self.point_id}', '--format', '{{.Names}}'], capture_output=True, text=True)
            
            # 如果容器已存在且正在运行，直接返回成功
            if f'wordpress-{self.point_id}' in check_wp.stdout and f'mysql-{self.point_id}' in check_mysql.stdout:
                print("🔍 检查容器运行状态...")
                wp_status = subprocess.run(['docker', 'ps', '--filter', f'name=wordpress-{self.point_id}', '--format', '{{.Status}}'], capture_output=True, text=True)
                if 'Up' in wp_status.stdout:
                    print(f"✅ 容器已存在且正在运行，端口 {self.point_id}")
                    return {"is_success": True, "url": f"status.taiko.asia:{self.point_id}"}
            
            # 创建Docker网络（如果不存在）
            print(f"🌐 创建Docker网络 wordpress-network-{self.point_id}...")
            subprocess.run(['docker', 'network', 'create', f'wordpress-network-{self.point_id}'], check=False, capture_output=True)
            print("✅ Docker网络创建完成")
            
            # 启动MySQL数据库容器
            print(f"🐬 启动MySQL数据库容器 mysql-{self.point_id}...")
            mysql_cmd = [
                'docker', 'run', '-d',
                '--name', f'mysql-{self.point_id}',
                '--network', f'wordpress-network-{self.point_id}',
                '-e', 'MYSQL_ROOT_PASSWORD=rootpassword',
                '-e', f'MYSQL_DATABASE=wordpress_{self.point_id}',
                '-e', f'MYSQL_USER=wpuser_{self.point_id}',
                '-e', f'MYSQL_PASSWORD=wppassword_{self.point_id}',
                'mysql:8.0'
            ]
            
            mysql_result = subprocess.run(mysql_cmd, capture_output=True, text=True)
            if mysql_result.returncode != 0:
                print(f"❌ MySQL容器启动失败: {mysql_result.stderr}")
                return {"is_success": False, "url": f"status.taiko.asia:{self.point_id}"}
            print("✅ MySQL容器启动成功")
            
            # 等待MySQL启动
            print("⏳ 等待MySQL数据库启动完成...")
            time.sleep(20)  # 增加等待时间到20秒
            
            # 检查MySQL是否真正准备好
            print("🔍 检查MySQL数据库连接...")
            mysql_ready = False
            for i in range(40):  # 最多等待40次，每次3秒
                try:
                    # 使用docker exec检查MySQL是否准备好接受连接
                    check_cmd = [
                        'docker', 'exec', f'mysql-{self.point_id}',
                        'mysqladmin', 'ping', '-h', 'localhost', '-u', 'root', '-prootpassword'
                    ]
                    result = subprocess.run(check_cmd, capture_output=True, text=True, timeout=5)
                    if result.returncode == 0:
                        mysql_ready = True
                        print(f"✅ MySQL在第{i+1}次检查时准备就绪")
                        break
                    else:
                        print(f"⏳ MySQL检查失败，返回码: {result.returncode}")
                except Exception as e:
                    print(f"⏳ MySQL检查异常: {str(e)}")
                print(f"⏳ 等待MySQL准备就绪... ({i+1}/40)")
                time.sleep(3)
            
            if not mysql_ready:
                print("❌ MySQL数据库启动超时")
                return {"is_success": False, "url": f"status.taiko.asia:{self.point_id}"}
            
            print("✅ MySQL数据库启动完成并准备就绪")
            
            # 显示MySQL容器状态用于调试
            print("🔍 检查MySQL容器状态...")
            mysql_logs = subprocess.run(['docker', 'logs', f'mysql-{self.point_id}', '--tail', '10'], capture_output=True, text=True)
            print(f"MySQL日志: {mysql_logs.stdout}")
            
            # 测试数据库连接
            print("🔍 测试数据库连接...")
            test_db_cmd = [
                'docker', 'exec', f'mysql-{self.point_id}',
                'mysql', '-u', f'wpuser_{self.point_id}', '-p' + f'wppassword_{self.point_id}',
                '-e', f'USE wordpress_{self.point_id}; SHOW TABLES;'
            ]
            db_test = subprocess.run(test_db_cmd, capture_output=True, text=True, timeout=10)
            if db_test.returncode == 0:
                print("✅ 数据库连接测试成功")
            else:
                print(f"⚠️ 数据库连接测试失败: {db_test.stderr}")
            
            # 启动WordPress容器
            print(f"🌐 启动WordPress容器 wordpress-{self.point_id}...")
            wp_cmd = [
                'docker', 'run', '-d',
                '--name', f'wordpress-{self.point_id}',
                '--network', f'wordpress-network-{self.point_id}',
                '-p', f'{self.point_id}:80',
                '-e', f'WORDPRESS_DB_HOST=mysql-{self.point_id}:3306',
                '-e', f'WORDPRESS_DB_NAME=wordpress_{self.point_id}',
                '-e', f'WORDPRESS_DB_USER=wpuser_{self.point_id}',
                '-e', f'WORDPRESS_DB_PASSWORD=wppassword_{self.point_id}',
                'wordpress:latest'
            ]
            
            wp_result = subprocess.run(wp_cmd, capture_output=True, text=True)
            if wp_result.returncode != 0:
                print(f"❌ WordPress容器启动失败: {wp_result.stderr}")
                return {"is_success": False, "url": f"status.taiko.asia:{self.point_id}"}
            print("✅ WordPress容器启动成功")
            
            # 显示WordPress容器状态用于调试
            print("🔍 检查WordPress容器状态...")
            wp_logs = subprocess.run(['docker', 'logs', f'wordpress-{self.point_id}', '--tail', '10'], capture_output=True, text=True)
            print(f"WordPress日志: {wp_logs.stdout}")
            
            # 等待WordPress启动
            print("⏳ 等待WordPress服务启动完成...")
            time.sleep(30)  # 增加等待时间到30秒
            
            # 检查WordPress是否可用
            print(f"🔍 检查WordPress服务可用性 (http://localhost:{self.point_id})...")
            wp_ready = False
            for i in range(30):  # 最多等待30次，每次5秒
                try:
                    response = requests.get(f"http://localhost:{self.point_id}", timeout=10)
                    if response.status_code == 200:
                        wp_ready = True
                        print(f"✅ WordPress在第{i+1}次检查时准备就绪")
                        break
                    else:
                        print(f"⏳ WordPress启动中... 状态码: {response.status_code} ({i+1}/30)")
                except Exception as e:
                    print(f"⏳ WordPress启动中... ({i+1}/30) - {str(e)}")
                time.sleep(5)
            
            if wp_ready:
                print(f"🎉 WordPress部署成功！访问地址: status.taiko.asia:{self.point_id}")
                return {"is_success": True, "url": f"status.taiko.asia:{self.point_id}"}
            else:
                print(f"❌ WordPress启动超时，端口 {self.point_id}")
                return {"is_success": False, "url": f"status.taiko.asia:{self.point_id}"}
                
        except Exception as e:
            print(f"❌ 部署过程中发生错误: {str(e)}")
            return {"is_success": False, "url": f"status.taiko.asia:{self.point_id}"}
    
    @staticmethod
    def batch_deploy(point_ids):
        """
        批量部署WordPress
        point_ids: 端口ID列表
        返回: 部署结果列表
        """
        print(f"🚀 开始批量部署WordPress，共 {len(point_ids)} 个端口: {point_ids}")
        results = []
        
        for i, point_id in enumerate(point_ids, 1):
            print(f"\n{'='*50}")
            print(f"📦 正在部署第 {i}/{len(point_ids)} 个WordPress (端口: {point_id})")
            print(f"{'='*50}")
            
            deployer = WordPressDeploy(point_id)
            result = deployer.deploy()
            results.append({
                'point_id': point_id,
                'result': result
            })
            
            if result['is_success']:
                print(f"✅ 端口 {point_id} 部署成功")
            else:
                print(f"❌ 端口 {point_id} 部署失败")
        
        # 显示批量部署总结
        print(f"\n{'='*50}")
        print("📊 批量部署总结")
        print(f"{'='*50}")
        successful = [r for r in results if r['result']['is_success']]
        failed = [r for r in results if not r['result']['is_success']]
        
        print(f"✅ 成功部署: {len(successful)} 个")
        print(f"❌ 部署失败: {len(failed)} 个")
        
        if successful:
            print("\n🎉 成功部署的WordPress站点:")
            for deployment in successful:
                print(f"  端口 {deployment['point_id']}: {deployment['result']['url']}")
        
        if failed:
            print("\n⚠️ 部署失败的端口:")
            for deployment in failed:
                print(f"  端口 {deployment['point_id']}")
        
        return results

