import os
import oss2
from dotenv import load_dotenv

class OSSHandler:
    """一个处理阿里云OSS上传和URL生成的工具类。"""
    def __init__(self):
        load_dotenv()
        self.access_key_id = os.getenv("OSS_ACCESS_KEY_ID")
        self.access_key_secret = os.getenv("OSS_ACCESS_KEY_SECRET")
        self.endpoint = os.getenv("OSS_ENDPOINT")
        self.bucket_name = os.getenv("OSS_BUCKET_NAME")

        if not all([self.access_key_id, self.access_key_secret, self.endpoint, self.bucket_name]):
            raise ValueError("错误：OSS配置不完整，请检查.env文件。")

        self.auth = oss2.Auth(self.access_key_id, self.access_key_secret)
        self.bucket = oss2.Bucket(self.auth, self.endpoint, self.bucket_name)
        print("OSS Handler 初始化成功。")

    def upload_file(self, local_file_path: str, object_name: str = None) -> str:
        """上传单个文件到OSS。"""
        if not object_name:
            object_name = os.path.basename(local_file_path)
        
        print(f"正在上传文件 '{local_file_path}' 到 OSS bucket '{self.bucket_name}'...")
        try:
            self.bucket.put_object_from_file(object_name, local_file_path)
            print(f"文件上传成功！OSS Object Name: {object_name}")
            return object_name
        except oss2.exceptions.OssError as e:
            print(f"OSS上传失败: {e}")
            raise

    def get_signed_url(self, object_name: str, expires: int = 3600) -> str:
        """为OSS上的文件生成一个带签名的临时访问URL。"""
        url = self.bucket.sign_url('GET', object_name, expires)
        print(f"为 '{object_name}' 生成的临时URL: {url}")
        return url

    # --- NEW METHOD ---
    def cleanup_bucket(self, prefix: str):
        """
        清理Bucket中指定前缀的所有文件。

        Args:
            prefix (str): 要删除的文件前缀，例如 'audio/' 或 'keyframes/'。
        """
        print(f"正在清理OSS Bucket '{self.bucket_name}' 中前缀为 '{prefix}' 的文件...")
        count = 0
        # ObjectIterator 会自动处理分页
        for obj in oss2.ObjectIterator(self.bucket, prefix=prefix):
            self.bucket.delete_object(obj.key)
            # print(f"  - 已删除: {obj.key}") # 如果需要详细日志可以取消注释
            count += 1
        print(f"清理完成，共删除了 {count} 个文件。")