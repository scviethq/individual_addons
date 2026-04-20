# Tích hợp JWT Authentication với base_rest Framework

## Vấn đề

`@jwt_required` decorator được thiết kế cho `http.Controller` thông thường, **KHÔNG hoạt động trực tiếp** với `base_rest` Component/Service vì:

1. **Decorator order**: `@restapi.method` wrap function trước, nên `@jwt_required` có thể không chạy đúng
2. **Request flow khác**: `base_rest` xử lý request qua Component pattern, không giống `http.Controller`
3. **Auth mechanism**: `base_rest` có cơ chế auth riêng thông qua `auth` parameter

## Giải pháp

### Cách 1: Verify JWT trong method body (Đơn giản - Khuyến nghị)

**Ưu điểm**: Đơn giản, không cần cấu hình phức tạp  
**Nhược điểm**: Phải gọi `verify_jwt_token()` ở mỗi method

```python
from odoo.addons.base_rest import restapi
from odoo.addons.component.core import Component
from odoo.addons.api_jwt_auth.services.base_rest_jwt_helper import verify_jwt_token
from odoo.exceptions import AccessDenied

class ProductService(Component):
    _inherit = "base.rest.service"
    _name = "product.service"
    _usage = "product"
    _collection = "your.collection.name"
    
    @restapi.method(
        [(["/search"], "GET")],
        input_param=PydanticModel(ProductSearchParam),
        output_param=PydanticModelList(ProductResponse),
        auth="none",  # ✅ Phải là "none" vì tự verify JWT
    )
    def search(self, **params):
        # ✅ Verify JWT token
        try:
            verify_jwt_token()
        except AccessDenied as e:
            # Trả về lỗi 401
            return {
                'error': 'Unauthorized',
                'message': str(e),
                'code': 'JWT_REQUIRED'
            }, 401
        
        # Lấy user_id từ JWT (nếu cần)
        user_id = request.jwt_user_id
        
        # Your code here
        productParam = ProductSearchParam.model_validate(params)
        domain = []
        # ...
        return res
```

### Cách 2: Tạo decorator tương thích với base_rest

**Ưu điểm**: Code gọn hơn, tái sử dụng được  
**Nhược điểm**: Phức tạp hơn một chút

```python
from functools import wraps
from odoo.addons.api_jwt_auth.services.base_rest_jwt_helper import verify_jwt_token
from odoo.exceptions import AccessDenied

def jwt_required_base_rest(f):
    """
    Decorator JWT cho base_rest service methods
    """
    @wraps(f)
    def wrapper(self, *args, **kwargs):
        try:
            verify_jwt_token()
        except AccessDenied as e:
            # Trả về error response
            return {
                'error': 'Unauthorized',
                'message': str(e),
                'code': 'JWT_REQUIRED'
            }, 401
        return f(self, *args, **kwargs)
    return wrapper

# Sử dụng:
class ProductService(Component):
    _inherit = "base.rest.service"
    _name = "product.service"
    _usage = "product"
    _collection = "your.collection.name"
    
    @restapi.method(
        [(["/search"], "GET")],
        input_param=PydanticModel(ProductSearchParam),
        output_param=PydanticModelList(ProductResponse),
        auth="none",
    )
    @jwt_required_base_rest  # ✅ Decorator tương thích với base_rest
    def search(self, **params):
        # JWT đã được verify, có thể dùng:
        user_id = request.jwt_user_id
        
        # Your code
        productParam = ProductSearchParam.model_validate(params)
        # ...
        return res
```

### Cách 3: Tạo Custom Authentication Provider (Nâng cao)

**Ưu điểm**: Tích hợp sâu với base_rest, dùng `auth="jwt_api_auth"`  
**Nhược điểm**: Phức tạp, cần tạo Component authentication provider

Cách này yêu cầu tạo authentication provider component, tương tự như `auth_jwt` module.

## So sánh các cách

| Cách | Độ phức tạp | Code gọn | Tái sử dụng | Khuyến nghị |
|------|-------------|----------|------------|-------------|
| Cách 1: Verify trong method | ⭐ Thấp | ⭐⭐ Trung bình | ⭐ Thấp | ✅ Cho demo/simple |
| Cách 2: Decorator custom | ⭐⭐ Trung bình | ⭐⭐⭐ Tốt | ⭐⭐⭐ Tốt | ✅✅ Khuyến nghị |
| Cách 3: Auth Provider | ⭐⭐⭐ Cao | ⭐⭐⭐ Tốt | ⭐⭐⭐ Tốt | ✅✅✅ Production |

## Ví dụ đầy đủ với Cách 2 (Khuyến nghị)

```python
# services/product_service.py
from odoo.addons.base_rest import restapi
from odoo.addons.component.core import Component
from odoo.addons.api_jwt_auth.services.base_rest_jwt_helper import verify_jwt_token, get_jwt_user_id
from odoo.exceptions import AccessDenied
from functools import wraps

def jwt_required_base_rest(f):
    """Decorator JWT cho base_rest"""
    @wraps(f)
    def wrapper(self, *args, **kwargs):
        try:
            verify_jwt_token()
        except AccessDenied as e:
            return {
                'error': 'Unauthorized',
                'message': str(e),
                'code': 'JWT_REQUIRED'
            }, 401
        return f(self, *args, **kwargs)
    return wrapper


class ProductService(Component):
    _inherit = "base.rest.service"
    _name = "product.service"
    _usage = "product"
    _collection = "your.collection.name"
    
    @restapi.method(
        [(["/search"], "GET")],
        input_param=PydanticModel(ProductSearchParam),
        output_param=PydanticModelList(ProductResponse),
        auth="none",  # ✅ Phải là "none"
    )
    @jwt_required_base_rest  # ✅ Verify JWT
    def search(self, **params):
        # JWT đã được verify
        user_id = get_jwt_user_id()
        
        productParam = ProductSearchParam.model_validate(params)
        domain = []
        if productParam.name:
            domain.append(("name", "like", productParam.name))
        
        res = []
        for p in self.env["product.product"].sudo().search(domain):
            res.append(ProductResponse.model_validate(p).model_dump())
        return res
```

## Lưu ý quan trọng

1. **`auth="none"` là bắt buộc**: Vì bạn tự verify JWT, không dùng auth của base_rest
2. **Error handling**: Phải handle `AccessDenied` exception và trả về response phù hợp
3. **Request context**: Sau khi verify, có thể dùng `request.jwt_user_id`, `request.jwt_public_key`
4. **Security**: Luôn verify JWT trước khi xử lý business logic

## Kết luận

**Khuyến nghị**: Sử dụng **Cách 2** (Custom decorator) vì:
- ✅ Code gọn, dễ đọc
- ✅ Tái sử dụng được
- ✅ Không quá phức tạp
- ✅ Tương thích với base_rest

Nếu cần tích hợp sâu hơn với base_rest ecosystem, có thể nâng cấp lên **Cách 3** (Auth Provider).
