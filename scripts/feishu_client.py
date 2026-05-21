import json
import os
import time
from typing import List
import lark_oapi as lark
from lark_oapi.api.auth.v3 import *
from lark_oapi.api.drive.v1 import *
from lark_oapi.api.docx.v1 import *
from PIL import Image

from markdown_parser import MarkdownParser


class FeishuClient:
    def __init__(self):
        self.app_id = os.getenv("FEISHU_APP_ID", "")
        self.app_secret = os.getenv("FEISHU_APP_SECRET", "")
        self.default_parent_folder_token = os.getenv("DEFAULT_PARENT_FOLDER_TOKEN", "")
        
        self.client = lark.Client.builder() \
            .app_id(self.app_id) \
            .app_secret(self.app_secret) \
            .log_level(lark.LogLevel.INFO) \
            .build()

        self.access_token = self._get_access_token()
    
    def _get_access_token(self):
        request: InternalTenantAccessTokenRequest = InternalTenantAccessTokenRequest.builder() \
            .request_body(InternalTenantAccessTokenRequestBody.builder()
                .app_id(self.app_id)
                .app_secret(self.app_secret)
            .build()) \
        .build()
        resp:InternalTenantAccessTokenResponse = self.client.auth.v3.tenant_access_token.internal(request)
        if resp.code != 0:
            raise Exception(f"获取访问令牌失败: {resp}")
        return json.loads(resp.raw.content).get('tenant_access_token')
        
    def create_folder(self, folder_name, parent_token=None):
        folder_name = folder_name.rsplit(' ', 1)[0]
        req = CreateFolderFileRequest.builder() \
            .request_body(CreateFolderFileRequestBody.builder()
                         .name(folder_name)
                         .folder_token(parent_token if parent_token else "")
                         .build()) \
            .build()
        resp:CreateFolderFileResponse = self.client.drive.v1.file.create_folder(req)
        if resp.code != 0:
            raise Exception(f"创建文件夹失败: {resp}")
        return resp.data.token

    def _upload_md_to_cloud(self, title, file_path, folder_token) -> str:
        print(f"[上传] {title}.md")
        with open(file_path, 'rb') as f:
            file_size = os.path.getsize(file_path)
            file_req: UploadAllFileRequest = UploadAllFileRequest.builder() \
                .request_body(UploadAllFileRequestBody.builder()
                    .file_name(title + ".md")
                    .parent_type("explorer")
                    .parent_node(folder_token)
                    .size(file_size)
                    .file(f)
                    .build()) \
            .build()
            file_resp: UploadAllFileResponse = self.client.drive.v1.file.upload_all(file_req)
        if file_resp.code != 0:
            raise Exception(f"上传md文件失败: code={file_resp.code}, msg={file_resp.msg}")
        return file_resp.data.file_token

    def _create_import_task(self, file_token, title, folder_token) -> str:
        import_req: CreateImportTaskRequest = CreateImportTaskRequest.builder() \
            .request_body(ImportTask.builder()
                .file_extension("md")
                .file_token(file_token)
                .type("docx")
                .file_name(title)
                .point(ImportTaskMountPoint.builder()
                    .mount_type(1)
                    .mount_key(folder_token)
                    .build())
                .build()) \
        .build()
        import_resp: CreateImportTaskResponse = self.client.drive.v1.import_task.create(import_req)
        if import_resp.code != 0:
            raise Exception(f"创建导入任务失败: {json.loads(import_resp)}")
        return import_resp.data.ticket 

    def _get_import_docx_token(self, ticket) -> str:
        request: GetImportTaskRequest = GetImportTaskRequest.builder() \
            .ticket(ticket) \
        .build()
        while True:
            response: GetImportTaskResponse = self.client.drive.v1.import_task.get(request)
            if response.code != 0:
                raise Exception(f"获取导入任务状态失败: {response}")
            job_status = response.data.result.job_status
            if job_status == 0:
                return response.data.result.token
            elif job_status in (1, 2):
                print("  导入处理中...")
            else:
                raise Exception(f"任务失败：{response.data.result.job_error_msg}")
            time.sleep(2)

    def import_md_to_docx(self, file_path, title, folder_token):
        with open(file_path, 'rb') as f:
            md_bytes = f.read()
        file_size = len(md_bytes)
        md_content = md_bytes

        # 解析图片需要文本内容
        with open(file_path, 'r', encoding='utf-8') as f:
            md_text = f.read()

        resolve_root = os.getenv("MARKDOWN_RESOLVE_ROOT", "").strip()
        _roots = [resolve_root] if resolve_root else None
        img_path_list: List = MarkdownParser.extract_images_from_markdown(
            file_path, md_text, extra_roots=_roots
        )

        file_token = self._upload_md_to_cloud(title, file_path, folder_token)
        ticket = self._create_import_task(file_token, title, folder_token)
        doc_token = self._get_import_docx_token(ticket)

        if img_path_list:
            self._update_document_images(doc_token, img_path_list)
        self._del_file(file_token)

    def _update_document_images(self, doc_token, img_path_list: List):
        request: ListDocumentBlockRequest = ListDocumentBlockRequest.builder() \
            .page_size(500) \
            .document_id(doc_token) \
            .document_revision_id(-1) \
        .build()
        img_path_index = 0

        while True:
            resp: ListDocumentBlockResponse = self.client.docx.v1.document_block.list(request)
            if resp.code != 0:
                raise Exception(f"获取文档块失败: {resp}")
            for block in resp.data.items:
                if block.block_type == 27 and img_path_index < len(img_path_list):
                    img_path = img_path_list[img_path_index]
                    image_token = self._upload_image_to_doc(img_path, block.block_id, doc_token)
                    img_path_index += 1
                    self._update_doc_image_block(img_path, block.block_id, doc_token, image_token)
            if not resp.data.has_more:
                break
            request.page_token = resp.data.page_token

    def _upload_image_to_doc(self, file_path, block_id, document_id):
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        image_content = open(file_path, "rb")
        extra: dict = { "drive_route_token": document_id }
        request: UploadAllMediaRequest = UploadAllMediaRequest.builder() \
            .request_body(UploadAllMediaRequestBody.builder()
                .file_name(file_name)
                .parent_node(block_id)
                .parent_type("docx_image")
                .size(file_size)
                .extra(json.dumps(extra, ensure_ascii=False, indent=2))  
                .file(image_content)
            .build()) \
        .build()
        resp: UploadAllMediaResponse = self.client.drive.v1.media.upload_all(request)
        if resp.code != 0:
            raise Exception(f"上传图片失败: {resp}")
        print(f"  图片上传成功: {file_name}")
        return resp.data.file_token

    def _update_doc_image_block(self, file_path, block_id, document_id, image_token):
        with Image.open(file_path) as img:
            width, height = img.size
        request: PatchDocumentBlockRequest = PatchDocumentBlockRequest.builder() \
            .document_id(document_id) \
            .block_id(block_id) \
            .document_revision_id(-1) \
            .request_body(UpdateBlockRequest.builder()
                .replace_image(ReplaceImageRequest.builder()
                    .token(image_token)
                    .width(width)
                    .height(height)
                    .build())
                .build()) \
        .build()
        response: PatchDocumentBlockResponse = self.client.docx.v1.document_block.patch(request)
        if response.code != 0:
            raise Exception(f"更新图片块失败: {response}")

    def _del_file(self, file_token): 
        request: DeleteFileRequest = DeleteFileRequest.builder() \
           .file_token(file_token) \
           .type("file")  \
        .build()
        resp: DeleteFileResponse = self.client.drive.v1.file.delete(request)
        if resp.code!= 0:
            raise Exception(f"删除文件失败: {json.loads(resp)}")
