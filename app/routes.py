"""Admin API and static hosting of the generated site."""

from __future__ import annotations

import re
import secrets

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, Response

from app.build import build_site
from app.copy import CATEGORIES, DUE_DILIGENCE_STATUS, HEAVY_METALS
from app.fields import OPTIONAL_BI, OPTIONAL_MONO, missing_required, normalize_show_fields
from app.qr_codes import product_url, qr_png, qr_svg
from app.security import AdminRequired, csrf_ok, ensure_csrf, login_ok, redirect, require_admin
from app.store import Store
from app.text import FormError, clean_email, clean_lines, clean_slug, clean_sort_order, clean_text, clean_url, clean_year_month
from app.uploads import checked, has_upload, read_image, read_pdf

admin_router = APIRouter(prefix="/admin")
public_router = APIRouter()

_UPLOAD_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
_COMPANY_FILES = ("logo", "brand_logo", "footer_logo", "collection_pdf", "due_diligence_pdf")


class _Uploads:
    def __init__(self, store: Store):
        self.store = store
        self.created: list[str] = []

    def put(self, current: str, upload, kind: str, remove: bool) -> str:
        if has_upload(upload):
            if kind == "image":
                payload, content_type = read_image(upload)
            elif kind == "pdf":
                payload, content_type = read_pdf(upload)
            else:
                raise FormError("不支持的文件类型")
            rel = self.store.save_upload(payload, content_type)
            self.created.append(rel)
            return rel
        if remove:
            return ""
        return current or ""

    def rollback(self) -> None:
        for rel in self.created:
            self.store.drop_upload_if_unused(rel)


def _render(request: Request, template: str, status_code: int = 200, **extra) -> HTMLResponse:
    from app.build import TEMPLATES

    html = TEMPLATES.get_template(template).render(
        csrf_token=ensure_csrf(request),
        flash=request.session.pop("flash", None),
        **extra,
    )
    return HTMLResponse(html, status_code=status_code)


def _store(request: Request) -> Store:
    return Store(request.app.state.settings.data_dir)


def _blank_party() -> dict:
    blank = {"en": "", "zh": ""}
    return {"name": dict(blank), "address": dict(blank), "email": ""}


def _blank_company() -> dict:
    blank = {"en": "", "zh": ""}
    return {
        "name": {"en": "", "zh": ""},
        "brand_name": "",
        "address": dict(blank),
        "website": "",
        "email": "",
        "footer_logo_alt": dict(blank),
        "logo": "",
        "brand_logo": "",
        "footer_logo": "",
        "collection_pdf": "",
        "eu_representative": _blank_party(),
        "importer": _blank_party(),
        "due_diligence_status": "pending",
        "due_diligence_pdf": "",
    }


def _party_from_form(form, prefix: str) -> dict:
    return {
        "name": {"en": clean_text(form.get(f"{prefix}_name_en"), 200), "zh": clean_text(form.get(f"{prefix}_name_zh"), 200)},
        "address": {
            "en": clean_text(form.get(f"{prefix}_address_en"), 500),
            "zh": clean_text(form.get(f"{prefix}_address_zh"), 500),
        },
        "email": clean_text(form.get(f"{prefix}_email"), 200),
    }


def _choice(value, allowed, default: str) -> str:
    text = clean_text(value, 40)
    return text if text in allowed else default


def _pair(en, zh) -> dict:
    return {"en": clean_text(en, 2000), "zh": clean_text(zh, 2000)}


@admin_router.get("/login")
def login_form(request: Request):
    if request.session.get("is_admin"):
        return redirect(request, "/admin/products")
    return _render(request, "admin/login.html")


@admin_router.post("/login")
async def login_submit(request: Request):
    form = await request.form()
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return _render(request, "admin/login.html", status_code=403, error="表单已过期，请刷新后重试。")
    settings = request.app.state.settings
    if not settings.admin_configured:
        return _render(
            request,
            "admin/login.html",
            status_code=503,
            error="服务器未配置 ADMIN_USERNAME / ADMIN_PASSWORD。",
        )
    username = str(form.get("username") or "")
    password = str(form.get("password") or "")
    if not login_ok(username, password, settings.admin_username, settings.admin_password):
        return _render(request, "admin/login.html", status_code=401, error="账号或密码不正确。")
    request.session.clear()
    request.session["is_admin"] = True
    request.session["csrf_token"] = secrets.token_urlsafe(32)
    return redirect(request, "/admin/products")


@admin_router.post("/logout")
async def logout(request: Request):
    form = await request.form()
    if csrf_ok(request, str(form.get("csrf_token") or "")):
        request.session.clear()
    return redirect(request, "/admin/login")


@admin_router.get("")
@admin_router.get("/")
def admin_home(request: Request):
    require_admin(request)
    return redirect(request, "/admin/products")


@admin_router.get("/static/{filename}")
def admin_static(filename: str):
    if filename != "admin.css":
        return HTMLResponse("Not found", status_code=404)
    from app.build import STATIC

    return FileResponse(STATIC / "admin.css")


@admin_router.get("/uploads/{name}")
def admin_upload(name: str, request: Request):
    require_admin(request)
    if not _UPLOAD_NAME.fullmatch(name):
        return HTMLResponse("Not found", status_code=404)
    path = _store(request).resolve_upload(f"uploads/{name}")
    if path is None or not path.is_file():
        return HTMLResponse("Not found", status_code=404)
    response = FileResponse(path)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    response.headers["Cache-Control"] = "private, no-store"
    return response


@admin_router.get("/company")
def company_form(request: Request):
    require_admin(request)
    company = _store(request).load_company() or _blank_company()
    return _render(request, "admin/company.html", title="公司信息", company=company)


@admin_router.post("/company")
async def company_save(request: Request):
    require_admin(request)
    form = await request.form()
    store = _store(request)
    current = store.load_company() or _blank_company()
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return _render(request, "admin/company.html", status_code=403, title="公司信息", company=current, error="表单已过期，请刷新后重试。")
    data = _blank_company()
    data.update(
        {
            "name": {
                "en": clean_text(form.get("name"), 200),
                "zh": clean_text(form.get("name_zh"), 200),
            },
            "brand_name": clean_text(form.get("brand_name"), 200),
            "address": {"en": clean_text(form.get("address_en"), 500), "zh": clean_text(form.get("address_zh"), 500)},
            "website": clean_text(form.get("website"), 300),
            "email": clean_text(form.get("email"), 200),
            "footer_logo_alt": {
                "en": clean_text(form.get("footer_alt_en"), 300),
                "zh": clean_text(form.get("footer_alt_zh"), 300),
            },
            "eu_representative": _party_from_form(form, "rep"),
            "importer": _party_from_form(form, "importer"),
            "due_diligence_status": _choice(form.get("due_diligence_status"), DUE_DILIGENCE_STATUS, "pending"),
        }
    )
    for key in _COMPANY_FILES:
        data[key] = current.get(key) or ""
    uploads = _Uploads(store)
    try:
        if not data["name"]["en"]:
            raise FormError("请填写公司名称")
        data["website"] = clean_url(form.get("website"))
        data["email"] = clean_email(form.get("email"))
        data["eu_representative"]["email"] = clean_email(data["eu_representative"]["email"])
        data["importer"]["email"] = clean_email(data["importer"]["email"])
        kinds = {
            "logo": "image",
            "brand_logo": "image",
            "footer_logo": "image",
            "collection_pdf": "pdf",
            "due_diligence_pdf": "pdf",
        }
        for key, kind in kinds.items():
            data[key] = uploads.put(current.get(key) or "", form.get(key), kind, checked(form, f"remove_{key}"))
        store.save_company(data)
        for key in _COMPANY_FILES:
            previous = current.get(key) or ""
            if previous and previous != data[key]:
                store.drop_upload_if_unused(previous)
        build_site(request.app.state.settings)
    except FormError as exc:
        uploads.rollback()
        for key in _COMPANY_FILES:
            data[key] = current.get(key) or ""
        return _render(request, "admin/company.html", status_code=400, title="公司信息", company=data, error=exc.message)
    return redirect(request, "/admin/company", "公司信息已保存，全部产品页已重新生成。")


@admin_router.get("/certifications")
def certification_list(request: Request):
    require_admin(request)
    store = _store(request)
    certifications = store.list_certifications()
    counts = {cert["id"]: len(store.products_using_certification(cert["id"])) for cert in certifications}
    return _render(
        request,
        "admin/certifications.html",
        title="认证库",
        certifications=certifications,
        counts=counts,
    )


@admin_router.get("/certifications/new")
def certification_new(request: Request):
    require_admin(request)
    return _render(
        request,
        "admin/certification_form.html",
        title="新建认证",
        heading="新建认证",
        action="/admin/certifications",
        certification=None,
        values=_cert_values(None),
    )


@admin_router.post("/certifications")
async def certification_create(request: Request):
    require_admin(request)
    return await _save_certification(request, None)


@admin_router.get("/certifications/{cert_id}/edit")
def certification_edit(cert_id: str, request: Request):
    require_admin(request)
    cert = _store(request).get_certification(cert_id)
    if cert is None:
        return redirect(request, "/admin/certifications", "未找到该认证。")
    return _render(
        request,
        "admin/certification_form.html",
        title="编辑认证",
        heading="编辑认证",
        action=f"/admin/certifications/{cert['id']}",
        certification=cert,
        values=_cert_values(cert),
    )


@admin_router.post("/certifications/{cert_id}")
async def certification_update(cert_id: str, request: Request):
    require_admin(request)
    return await _save_certification(request, cert_id)


@admin_router.post("/certifications/{cert_id}/delete")
async def certification_delete(cert_id: str, request: Request):
    require_admin(request)
    form = await request.form()
    store = _store(request)
    cert = store.get_certification(cert_id)
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return redirect(request, "/admin/certifications", "表单已过期，请刷新后重试。")
    if cert is None:
        return redirect(request, "/admin/certifications", "未找到该认证。")
    if store.products_using_certification(cert_id):
        return redirect(request, "/admin/certifications", "仍有产品使用该认证，不能删除。")
    store.delete_certification(cert_id)
    store.drop_upload_if_unused(cert.get("icon") or "")
    store.drop_upload_if_unused(cert.get("document") or "")
    build_site(request.app.state.settings)
    return redirect(request, "/admin/certifications", "认证已删除，产品页已重新生成。")


async def _save_certification(request: Request, cert_id: str | None):
    form = await request.form()
    store = _store(request)
    current = store.get_certification(cert_id) if cert_id else None
    if cert_id and current is None:
        return redirect(request, "/admin/certifications", "未找到该认证。")
    values = {
        "id": current["id"] if current else clean_text(form.get("id"), 80),
        "name": clean_text(form.get("name"), 120),
        "description_en": clean_text(form.get("description_en"), 2000),
        "description_zh": clean_text(form.get("description_zh"), 2000),
        "sort_order": clean_text(form.get("sort_order"), 8) or "0",
        "placement": "waste_icon" if clean_text(form.get("placement")) == "waste_icon" else "marks",
        "number": clean_text(form.get("number"), 120),
        "issued_on": clean_text(form.get("issued_on"), 40),
        "valid_until": clean_text(form.get("valid_until"), 40),
        "scope_en": clean_text(form.get("scope_en"), 500),
        "scope_zh": clean_text(form.get("scope_zh"), 500),
        "status": _choice(form.get("status"), {"required", "pending", "historical", "expired", "incomplete"}, "pending"),
        "level": _choice(form.get("level"), {"model", "company"}, "model"),
        "show_on_public": checked(form, "show_on_public"),
    }
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return _cert_error(request, current, values, "表单已过期，请刷新后重试。", 403)
    uploads = _Uploads(store)
    try:
        if current is None:
            values["id"] = clean_slug(form.get("id"))
            if store.get_certification(values["id"]):
                raise FormError("该标识已存在")
        if not values["name"]:
            raise FormError("请填写名称")
        sort_order = clean_sort_order(form.get("sort_order"))
        icon = uploads.put(current.get("icon") if current else "", form.get("icon"), "image", False)
        document = uploads.put(
            current.get("document") if current else "",
            form.get("document"),
            "pdf",
            checked(form, "remove_document"),
        )
        if not icon and not (current and current.get("icon")):
            icon = ""
        data = {
            "id": values["id"],
            "name": values["name"],
            "description": {"en": values["description_en"], "zh": values["description_zh"]},
            "placement": values["placement"],
            "sort_order": sort_order,
            "icon": icon,
            "document": document,
            "number": values["number"],
            "issued_on": values["issued_on"],
            "valid_until": values["valid_until"],
            "scope": {"en": values["scope_en"], "zh": values["scope_zh"]},
            "status": values["status"],
            "level": values["level"],
            "show_on_public": values["show_on_public"],
        }
        store.save_certification(data)
        if current:
            for previous in (current.get("icon") or "", current.get("document") or ""):
                if previous and previous not in {icon, document}:
                    store.drop_upload_if_unused(previous)
        build_site(request.app.state.settings)
    except FormError as exc:
        uploads.rollback()
        return _cert_error(request, current, values, exc.message, 400)
    return redirect(request, "/admin/certifications", "认证已保存，全部产品页已重新生成。")


def _cert_values(cert: dict | None) -> dict:
    if cert is None:
        return {
            "id": "",
            "name": "",
            "description_en": "",
            "description_zh": "",
            "sort_order": 0,
            "placement": "marks",
            "number": "",
            "issued_on": "",
            "valid_until": "",
            "scope_en": "",
            "scope_zh": "",
            "status": "pending",
            "level": "model",
            "show_on_public": False,
        }
    return {
        "id": cert["id"],
        "name": cert["name"],
        "description_en": cert["description"]["en"],
        "description_zh": cert["description"]["zh"],
        "sort_order": cert["sort_order"],
        "placement": cert["placement"],
        "number": cert["number"],
        "issued_on": cert["issued_on"],
        "valid_until": cert["valid_until"],
        "scope_en": cert["scope"]["en"],
        "scope_zh": cert["scope"]["zh"],
        "status": cert["status"],
        "level": cert["level"],
        "show_on_public": bool(cert.get("show_on_public")),
    }


def _cert_error(request, current, values, message, status_code):
    return _render(
        request,
        "admin/certification_form.html",
        status_code=status_code,
        title="认证",
        heading="编辑认证" if current else "新建认证",
        action=f"/admin/certifications/{current['id']}" if current else "/admin/certifications",
        certification=current,
        values=values,
        error=message,
    )


@admin_router.get("/products")
def product_list(request: Request):
    require_admin(request)
    store = _store(request)
    company = store.load_company()
    products = store.list_products()
    gap_counts = {product["slug"]: len(missing_required(product, company)) for product in products}
    return _render(
        request,
        "admin/products.html",
        title="产品",
        products=products,
        gap_counts=gap_counts,
    )


@admin_router.post("/rebuild")
async def rebuild(request: Request):
    require_admin(request)
    form = await request.form()
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return redirect(request, "/admin/products", "表单已过期，请刷新后重试。")
    build_site(request.app.state.settings)
    return redirect(request, "/admin/products", "已重新生成全部公开页。")


@admin_router.get("/products/new")
def product_new(request: Request):
    require_admin(request)
    store = _store(request)
    return _render(
        request,
        "admin/product_form.html",
        title="新建产品",
        heading="新建产品",
        action="/admin/products",
        product=None,
        company=store.load_company() or _blank_company(),
        values=_product_values(None),
        certifications=store.list_certifications(),
        categories=CATEGORIES,
        optional_mono=OPTIONAL_MONO,
        optional_bi=OPTIONAL_BI,
        gaps=[],
        selected_ids=[],
    )


@admin_router.post("/products")
async def product_create(request: Request):
    require_admin(request)
    return await _save_product(request, None)


@admin_router.get("/products/{slug}/edit")
def product_edit(slug: str, request: Request):
    require_admin(request)
    store = _store(request)
    product = store.get_product(slug)
    if product is None:
        return redirect(request, "/admin/products", "未找到该产品。")
    return _render(
        request,
        "admin/product_form.html",
        title="编辑产品",
        heading="编辑产品",
        action=f"/admin/products/{product['slug']}",
        product=product,
        company=store.load_company() or _blank_company(),
        values=_product_values(product),
        certifications=store.list_certifications(),
        categories=CATEGORIES,
        optional_mono=OPTIONAL_MONO,
        optional_bi=OPTIONAL_BI,
        gaps=missing_required(product, store.load_company()),
        selected_ids=product["certification_ids"],
    )


@admin_router.post("/products/{slug}")
async def product_update(slug: str, request: Request):
    require_admin(request)
    return await _save_product(request, slug)


@admin_router.post("/products/{slug}/unpublish")
async def product_unpublish(slug: str, request: Request):
    require_admin(request)
    return await _set_published(request, slug, False)


@admin_router.post("/products/{slug}/publish")
async def product_publish(slug: str, request: Request):
    require_admin(request)
    return await _set_published(request, slug, True)


async def _set_published(request: Request, slug: str, published: bool):
    form = await request.form()
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return redirect(request, "/admin/products", "表单已过期，请刷新后重试。")
    store = _store(request)
    product = store.get_product(slug)
    if product is None:
        return redirect(request, "/admin/products", "未找到该产品。")
    product["published"] = published
    store.save_product(product)
    build_site(request.app.state.settings)
    message = "已重新发布，公开页已生成。" if published else "已下架。公开页已移除，扫码会看到提示。"
    return redirect(request, "/admin/products", message)


@admin_router.post("/products/{slug}/delete")
async def product_delete(slug: str, request: Request):
    require_admin(request)
    form = await request.form()
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return redirect(request, "/admin/products", "表单已过期，请刷新后重试。")
    store = _store(request)
    product = store.get_product(slug)
    if product is None:
        return redirect(request, "/admin/products", "未找到该产品。")
    uploads = [product.get("image") or "", product.get("doc_pdf") or ""]
    store.delete_product(slug)
    for previous in uploads:
        if previous:
            store.drop_upload_if_unused(previous)
    build_site(request.app.state.settings)
    return redirect(request, "/admin/products", "产品已删除，公开页已重新生成。")


@admin_router.get("/products/{slug}/qr.png")
def product_qr_png(slug: str, request: Request):
    return _qr(request, slug, "png")


@admin_router.get("/products/{slug}/qr.svg")
def product_qr_svg(slug: str, request: Request):
    return _qr(request, slug, "svg")


def _qr(request: Request, slug: str, kind: str):
    require_admin(request)
    product = _store(request).get_product(slug)
    if product is None:
        return HTMLResponse("未找到产品", status_code=404)
    url = product_url(request.app.state.settings.public_base_url, product["slug"])
    if kind == "svg":
        body = qr_svg(url)
        media_type = "image/svg+xml"
        filename = f"{product['slug']}.svg"
    else:
        body = qr_png(url)
        media_type = "image/png"
        filename = f"{product['slug']}.png"
    return Response(
        content=body,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox",
        },
    )


async def _save_product(request: Request, slug: str | None):
    form = await request.form()
    store = _store(request)
    current = store.get_product(slug) if slug else None
    if slug and current is None:
        return redirect(request, "/admin/products", "未找到该产品。")
    values = _product_values_from_form(form, current)
    selected = _selected_certs(store, form)
    if not csrf_ok(request, str(form.get("csrf_token") or "")):
        return _product_error(request, store, current, values, selected, "表单已过期，请刷新后重试。", 403)
    uploads = _Uploads(store)
    try:
        if current is None:
            product_slug = clean_slug(form.get("slug"))
            if store.get_product(product_slug):
                raise FormError("该链接标识已存在")
        else:
            product_slug = current["slug"]
        if not values["model"]:
            raise FormError("请填写型号")
        values["made_on"] = clean_year_month(values["made_on"])
        image = uploads.put(current.get("image") if current else "", form.get("image"), "image", checked(form, "remove_image"))
        doc_pdf = uploads.put(current.get("doc_pdf") if current else "", form.get("doc_pdf"), "pdf", checked(form, "remove_doc"))
        data = {
            "slug": product_slug,
            "published": values["published"],
            "is_example": False,
            "category": CATEGORIES[values["category_code"]] if values["category_code"] in CATEGORIES else {"en": "", "zh": ""},
            "category_code": values["category_code"] if values["category_code"] in CATEGORIES else "",
            "category_suggested": values["category_suggested"],
            "name": _pair(values["name_en"], values["name_zh"]),
            "brand": _pair(values["brand_en"], values["brand_zh"]),
            "model": values["model"],
            "iec_designation": values["iec_designation"],
            "place_of_origin": _pair(values["origin_en"], values["origin_zh"]),
            "nominal_voltage": values["nominal_voltage"],
            "rated_capacity": values["rated_capacity"],
            "rated_energy": values["rated_energy"],
            "typical_capacity": values["typical_capacity"],
            "minimum_capacity": values["minimum_capacity"],
            "weight": values["weight"],
            "dimensions": values["dimensions"],
            "nominal_voltage": values["nominal_voltage"],
            "charge_voltage": values["charge_voltage"],
            "cutoff_voltage": values["cutoff_voltage"],
            "max_charge_current": values["max_charge_current"],
            "max_discharge_current": values["max_discharge_current"],
            "internal_resistance": values["internal_resistance"],
            "cycle_life": values["cycle_life"],
            "cell_configuration": values["cell_configuration"],
            "shipment_voltage": values["shipment_voltage"],
            "plant_name": _pair(values["plant_name_en"], values["plant_name_zh"]),
            "charge_temperature": _pair(values["charge_temperature_en"], values["charge_temperature_zh"]),
            "discharge_temperature": _pair(values["discharge_temperature_en"], values["discharge_temperature_zh"]),
            "storage_conditions": _pair(values["storage_conditions_en"], values["storage_conditions_zh"]),
            "safety_notes": _pair(values["safety_notes_en"], values["safety_notes_zh"]),
            "intended_use": _pair(values["intended_use_en"], values["intended_use_zh"]),
            "reference_standard": _pair(values["reference_standard_en"], values["reference_standard_zh"]),
            "show_fields": values["show_fields"],
            "appearance": _pair(values["appearance_en"], values["appearance_zh"]),
            "electrochemical_system": _pair(values["chemistry_en"], values["chemistry_zh"]),
            "hazardous_substances": _pair(values["hazard_en"], values["hazard_zh"]),
            "extinguishing_agents": _pair(values["extinguisher_en"], values["extinguisher_zh"]),
            "key_raw_materials": _pair(values["materials_en"], values["materials_zh"]),
            "heavy_metals": values["heavy_metals"],
            "test_reports": clean_lines(values["test_reports"]),
            "unit_code": values["unit_code"],
            "made_on": values["made_on"],
            "doc_number": values["doc_number"],
            "doc_issued_on": values["doc_issued_on"],
            "doc_signatory": values["doc_signatory"],
            "doc_languages": values["doc_languages"],
            "image": image,
            "doc_pdf": doc_pdf,
            "certification_ids": selected,
            "is_demo": values["is_demo"],
            "demo_fields": values["demo_fields"],
            "mercury_status": _pair(values["mercury_en"], values["mercury_zh"]),
            "cadmium_status": _pair(values["cadmium_en"], values["cadmium_zh"]),
            "lead_status": _pair(values["lead_en"], values["lead_zh"]),
            "product_importer": {
                "name": _pair(values["pi_name_en"], values["pi_name_zh"]),
                "address": _pair(values["pi_address_en"], values["pi_address_zh"]),
                "email": clean_email(values["pi_email"]),
            },
            "product_representative": {
                "name": _pair(values["pr_name_en"], values["pr_name_zh"]),
                "address": _pair(values["pr_address_en"], values["pr_address_zh"]),
                "email": clean_email(values["pr_email"]),
            },
        }
        if current:
            for key in ("reveal_cert_ids",):
                if key in current:
                    data[key] = current[key]
        if "manufacturer_name_zh" in form or "manufacturer_name_en" in form:
            company = store.load_company() or _blank_company()
            company["name"] = _pair(
                clean_text(form.get("manufacturer_name_en"), 200),
                clean_text(form.get("manufacturer_name_zh"), 200),
            )
            company["address"] = {
                "en": clean_text(form.get("manufacturer_address_en"), 500),
                "zh": clean_text(form.get("manufacturer_address_zh"), 500),
            }
            company["email"] = clean_email(form.get("manufacturer_email"))
            company["website"] = clean_url(form.get("manufacturer_website"))
            store.save_company(company)
        store.save_product(data)
        if current:
            for previous in (current.get("image") or "", current.get("doc_pdf") or ""):
                if previous and previous not in {image, doc_pdf}:
                    store.drop_upload_if_unused(previous)
        build_site(request.app.state.settings)
    except FormError as exc:
        uploads.rollback()
        return _product_error(request, store, current, values, selected, exc.message, 400)
    return redirect(request, "/admin/products", "产品已保存，公开页已重新生成。")


def _optional_form_defaults() -> dict:
    values = {key: "" for key, _zh, _en in OPTIONAL_MONO}
    for key, _zh, _en in OPTIONAL_BI:
        values[f"{key}_en"] = ""
        values[f"{key}_zh"] = ""
    values["plant_name_en"] = ""
    values["plant_name_zh"] = ""
    values["typical_capacity"] = ""
    values["minimum_capacity"] = ""
    values["show_fields"] = normalize_show_fields(None)
    return values


def _optional_form_from_product(product: dict) -> dict:
    values = _optional_form_defaults()
    for key, _zh, _en in OPTIONAL_MONO:
        values[key] = product.get(key) or ""
    for key, _zh, _en in OPTIONAL_BI:
        pair = product.get(key) or {"en": "", "zh": ""}
        values[f"{key}_en"] = pair.get("en") or ""
        values[f"{key}_zh"] = pair.get("zh") or ""
    plant = product.get("plant_name") or {"en": "", "zh": ""}
    values["plant_name_en"] = plant.get("en") or ""
    values["plant_name_zh"] = plant.get("zh") or ""
    values["typical_capacity"] = product.get("typical_capacity") or ""
    values["minimum_capacity"] = product.get("minimum_capacity") or ""
    values["show_fields"] = normalize_show_fields(product.get("show_fields"))
    return values


def _product_values(product: dict | None) -> dict:
    if product is None:
        blank = {
            "slug": "",
            "published": True,
            "category_code": "",
            "category_suggested": False,
            "name_en": "",
            "name_zh": "",
            "brand_en": "",
            "brand_zh": "",
            "model": "",
            "iec_designation": "",
            "origin_en": "",
            "origin_zh": "",
            "nominal_voltage": "",
            "rated_capacity": "",
            "rated_energy": "",
            "weight": "",
            "dimensions": "",
            "appearance_en": "",
            "appearance_zh": "",
            "chemistry_en": "",
            "chemistry_zh": "",
            "hazard_en": "",
            "hazard_zh": "",
            "extinguisher_en": "",
            "extinguisher_zh": "",
            "materials_en": "",
            "materials_zh": "",
            "heavy_metals": "pending",
            "test_reports": "",
            "unit_code": "",
            "made_on": "",
            "doc_number": "",
            "doc_issued_on": "",
            "doc_signatory": "",
            "doc_languages": "",
            "is_demo": False,
            "demo_fields": [],
            "mercury_en": "",
            "mercury_zh": "",
            "cadmium_en": "",
            "cadmium_zh": "",
            "lead_en": "",
            "lead_zh": "",
            "pi_name_en": "",
            "pi_name_zh": "",
            "pi_address_en": "",
            "pi_address_zh": "",
            "pi_email": "",
            "pr_name_en": "",
            "pr_name_zh": "",
            "pr_address_en": "",
            "pr_address_zh": "",
            "pr_email": "",
        }
        blank.update(_optional_form_defaults())
        return blank
    loaded = {
        "slug": product["slug"],
        "published": bool(product["published"]),
        "category_code": product.get("category_code") or "",
        "category_suggested": bool(product.get("category_suggested")),
        "name_en": product["name"]["en"],
        "name_zh": product["name"]["zh"],
        "brand_en": product["brand"]["en"],
        "brand_zh": product["brand"]["zh"],
        "model": product["model"],
        "iec_designation": product["iec_designation"],
        "origin_en": product["place_of_origin"]["en"],
        "origin_zh": product["place_of_origin"]["zh"],
        "nominal_voltage": product["nominal_voltage"],
        "rated_capacity": product["rated_capacity"],
        "rated_energy": product["rated_energy"],
        "weight": product["weight"],
        "dimensions": product["dimensions"],
        "appearance_en": product["appearance"]["en"],
        "appearance_zh": product["appearance"]["zh"],
        "chemistry_en": product["electrochemical_system"]["en"],
        "chemistry_zh": product["electrochemical_system"]["zh"],
        "hazard_en": product["hazardous_substances"]["en"],
        "hazard_zh": product["hazardous_substances"]["zh"],
        "extinguisher_en": product["extinguishing_agents"]["en"],
        "extinguisher_zh": product["extinguishing_agents"]["zh"],
        "materials_en": product["key_raw_materials"]["en"],
        "materials_zh": product["key_raw_materials"]["zh"],
        "heavy_metals": product.get("heavy_metals") or "pending",
        "test_reports": "\n".join(product.get("test_reports") or []),
        "unit_code": product.get("unit_code") or "",
        "made_on": product.get("made_on") or "",
        "doc_number": product.get("doc_number") or "",
        "doc_issued_on": product.get("doc_issued_on") or "",
        "doc_signatory": product.get("doc_signatory") or "",
        "doc_languages": product.get("doc_languages") or "",
        "is_demo": bool(product.get("is_demo")),
        "demo_fields": list(product.get("demo_fields") or []),
        "mercury_en": (product.get("mercury_status") or {}).get("en") or "",
        "mercury_zh": (product.get("mercury_status") or {}).get("zh") or "",
        "cadmium_en": (product.get("cadmium_status") or {}).get("en") or "",
        "cadmium_zh": (product.get("cadmium_status") or {}).get("zh") or "",
        "lead_en": (product.get("lead_status") or {}).get("en") or "",
        "lead_zh": (product.get("lead_status") or {}).get("zh") or "",
        "pi_name_en": (product.get("product_importer") or {}).get("name", {}).get("en") or "",
        "pi_name_zh": (product.get("product_importer") or {}).get("name", {}).get("zh") or "",
        "pi_address_en": (product.get("product_importer") or {}).get("address", {}).get("en") or "",
        "pi_address_zh": (product.get("product_importer") or {}).get("address", {}).get("zh") or "",
        "pi_email": (product.get("product_importer") or {}).get("email") or "",
        "pr_name_en": (product.get("product_representative") or {}).get("name", {}).get("en") or "",
        "pr_name_zh": (product.get("product_representative") or {}).get("name", {}).get("zh") or "",
        "pr_address_en": (product.get("product_representative") or {}).get("address", {}).get("en") or "",
        "pr_address_zh": (product.get("product_representative") or {}).get("address", {}).get("zh") or "",
        "pr_email": (product.get("product_representative") or {}).get("email") or "",
    }
    loaded.update(_optional_form_from_product(product))
    return loaded


def _product_values_from_form(form, current: dict | None) -> dict:
    values = _product_values(current)
    if current is None:
        values["slug"] = clean_text(form.get("slug"), 80)
    values.update(
        {
            "published": checked(form, "published"),
            "category_code": _choice(form.get("category_code"), CATEGORIES, ""),
            "category_suggested": checked(form, "category_suggested"),
            "name_en": clean_text(form.get("name_en"), 200),
            "name_zh": clean_text(form.get("name_zh"), 200),
            "brand_en": clean_text(form.get("brand_en"), 200),
            "brand_zh": clean_text(form.get("brand_zh"), 200),
            "model": clean_text(form.get("model"), 200),
            "iec_designation": clean_text(form.get("iec_designation"), 120),
            "origin_en": clean_text(form.get("origin_en"), 500),
            "origin_zh": clean_text(form.get("origin_zh"), 500),
            "nominal_voltage": clean_text(form.get("nominal_voltage"), 80),
            "rated_capacity": clean_text(form.get("rated_capacity"), 80),
            "rated_energy": clean_text(form.get("rated_energy"), 80),
            "weight": clean_text(form.get("weight"), 80),
            "dimensions": clean_text(form.get("dimensions"), 120),
            "appearance_en": clean_text(form.get("appearance_en"), 200),
            "appearance_zh": clean_text(form.get("appearance_zh"), 200),
            "chemistry_en": clean_text(form.get("chemistry_en"), 2000),
            "chemistry_zh": clean_text(form.get("chemistry_zh"), 2000),
            "hazard_en": clean_text(form.get("hazard_en"), 2000),
            "hazard_zh": clean_text(form.get("hazard_zh"), 2000),
            "extinguisher_en": clean_text(form.get("extinguisher_en"), 2000),
            "extinguisher_zh": clean_text(form.get("extinguisher_zh"), 2000),
            "materials_en": clean_text(form.get("materials_en"), 2000),
            "materials_zh": clean_text(form.get("materials_zh"), 2000),
            "heavy_metals": _choice(form.get("heavy_metals"), HEAVY_METALS, "pending"),
            "test_reports": str(form.get("test_reports") or ""),
            "unit_code": clean_text(form.get("unit_code"), 120),
            "made_on": clean_text(form.get("made_on"), 40),
            "doc_number": clean_text(form.get("doc_number"), 120),
            "doc_issued_on": clean_text(form.get("doc_issued_on"), 40),
            "doc_signatory": clean_text(form.get("doc_signatory"), 200),
            "doc_languages": clean_text(form.get("doc_languages"), 200),
            "is_demo": checked(form, "is_demo"),
            "demo_fields": [
                key
                for key, flag in (("unit_code", "demo_unit_code"), ("made_on", "demo_made_on"))
                if checked(form, flag)
            ],
            "mercury_en": clean_text(form.get("mercury_en"), 200),
            "mercury_zh": clean_text(form.get("mercury_zh"), 200),
            "cadmium_en": clean_text(form.get("cadmium_en"), 200),
            "cadmium_zh": clean_text(form.get("cadmium_zh"), 200),
            "lead_en": clean_text(form.get("lead_en"), 200),
            "lead_zh": clean_text(form.get("lead_zh"), 200),
            "pi_name_en": clean_text(form.get("pi_name_en"), 200),
            "pi_name_zh": clean_text(form.get("pi_name_zh"), 200),
            "pi_address_en": clean_text(form.get("pi_address_en"), 500),
            "pi_address_zh": clean_text(form.get("pi_address_zh"), 500),
            "pi_email": clean_text(form.get("pi_email"), 200),
            "pr_name_en": clean_text(form.get("pr_name_en"), 200),
            "pr_name_zh": clean_text(form.get("pr_name_zh"), 200),
            "pr_address_en": clean_text(form.get("pr_address_en"), 500),
            "pr_address_zh": clean_text(form.get("pr_address_zh"), 500),
            "pr_email": clean_text(form.get("pr_email"), 200),
        }
    )
    for key, _zh, _en in OPTIONAL_MONO:
        values[key] = clean_text(form.get(key), 500)
    for key, _zh, _en in OPTIONAL_BI:
        values[f"{key}_en"] = clean_text(form.get(f"{key}_en"), 2000)
        values[f"{key}_zh"] = clean_text(form.get(f"{key}_zh"), 2000)
    values["plant_name_en"] = clean_text(form.get("plant_name_en"), 200)
    values["plant_name_zh"] = clean_text(form.get("plant_name_zh"), 200)
    values["typical_capacity"] = clean_text(form.get("typical_capacity"), 80)
    values["minimum_capacity"] = clean_text(form.get("minimum_capacity"), 80)
    values["show_fields"] = normalize_show_fields(
        {key: checked(form, f"show_{key}") for key in normalize_show_fields(None)}
    )
    return values


def _selected_certs(store: Store, form) -> list[str]:
    picked = {clean_text(item, 80) for item in form.getlist("certification_ids")}
    return [cert["id"] for cert in store.list_certifications() if cert["id"] in picked]


def _product_error(request, store, current, values, selected, message, status_code):
    return _render(
        request,
        "admin/product_form.html",
        status_code=status_code,
        title="产品",
        heading="编辑产品" if current else "新建产品",
        action=f"/admin/products/{current['slug']}" if current else "/admin/products",
        product=current,
        company=store.load_company() or _blank_company(),
        values=values,
        certifications=store.list_certifications(),
        categories=CATEGORIES,
        optional_mono=OPTIONAL_MONO,
        optional_bi=OPTIONAL_BI,
        gaps=missing_required(current, store.load_company()) if current else [],
        selected_ids=selected,
        error=message,
    )


def _notice(settings, status_code: int) -> HTMLResponse:
    path = settings.site_dir / "notice" / "index.html"
    if path.is_file():
        return HTMLResponse(path.read_text(encoding="utf-8"), status_code=status_code)
    return HTMLResponse("This compliance page is unavailable.", status_code=status_code)


@public_router.get("/health")
def health():
    return {"status": "ok"}


@public_router.get("/")
def home(request: Request):
    path = request.app.state.settings.site_dir / "index.html"
    if not path.is_file():
        return _notice(request.app.state.settings, 404)
    return FileResponse(path)


@public_router.get("/p/{slug}")
@public_router.get("/p/{slug}/")
def product_page(slug: str, request: Request):
    settings = request.app.state.settings
    if not _slug_ok(slug):
        return _notice(settings, 404)
    product_path = (settings.site_dir / "p" / slug / "index.html").resolve()
    root = (settings.site_dir / "p").resolve()
    if root not in product_path.parents or not product_path.is_file():
        return _notice(settings, 404)
    return FileResponse(product_path)


@public_router.get("/p/{slug}/index.html")
def product_index(slug: str, request: Request):
    return product_page(slug, request)


def _slug_ok(slug: str) -> bool:
    try:
        return clean_slug(slug) == slug
    except FormError:
        return False


@public_router.get("/assets/{rel:path}")
def site_asset(rel: str, request: Request):
    root = (request.app.state.settings.site_dir / "assets").resolve()
    path = (root / rel).resolve()
    if root not in path.parents or not path.is_file():
        return HTMLResponse("Not found", status_code=404)
    response = FileResponse(path)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if path.suffix == ".svg":
        response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    return response


@public_router.api_route("/{path:path}", methods=["GET", "HEAD"])
def missing(path: str, request: Request):
    return _notice(request.app.state.settings, 404)
