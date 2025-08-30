/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
//! ### Logging Unimplemented
//! Many error handling in the current module should be logged,
//! and since the log module has not yet been completed,
//! it will return false or mark it as unimplemented

#![feature(io_error_more)]

use std::{fs, fs::Metadata, io::ErrorKind};

#[cfg(windows)]
use windows::{
    Win32::{
        Foundation::{CloseHandle, ERROR_SUCCESS, HANDLE, HLOCAL, LocalFree},
        Security::{
            Authorization::{GetNamedSecurityInfoA, SE_FILE_OBJECT},
            EqualSid, GetTokenInformation, OWNER_SECURITY_INFORMATION, PSECURITY_DESCRIPTOR, PSID,
            TOKEN_QUERY, TOKEN_USER, TokenUser,
        },
        System::Threading::{GetCurrentProcess, OpenProcessToken},
    },
    core::PCSTR,
};

use self::FileErrorKind::*;

pub enum FileErrorKind<'a> {
    ErrorNone,
    InvalidFileName(&'a str),
    NoSuchFile(&'a str),
    DirNotSupported(&'a str),
    UnknownError(String, &'a str),
    UnsupportedFIleType(&'a str),
    BadPermission(&'a str),
    InconsistentOwner(&'a str),
    BadFile(&'a str),
}

pub struct FileExt;

impl FileExt {
    pub fn validate(path: &str) -> FileErrorKind {
        let mut metadata = fs::metadata(path);

        match metadata {
            Ok(ref mut meta) => {
                if meta.is_dir() {
                    return DirNotSupported(path);
                }

                if meta.is_symlink() {
                    let path = fs::read_link(path).unwrap();
                    *meta = fs::metadata(path).unwrap();
                }

                #[cfg(unix)]
                {
                    use std::os::unix::fs::MetadataExt;

                    let mode = meta.mode();
                    if mode & 0o400 == 0 || mode & 0o022 != 0 {
                        return BadPermission(path);
                    }
                }

                #[cfg(windows)]
                if !check_owner(path) {
                    return InconsistentOwner(path);
                }

                #[cfg(unix)]
                if !check_owner(meta) {
                    return InconsistentOwner(path);
                }
            }
            Err(e) =>
                return match e.kind() {
                    ErrorKind::InvalidFilename => InvalidFileName(path),
                    ErrorKind::NotFound => NoSuchFile(path),
                    _ => UnknownError(e.to_string(), path),
                },
        }

        ErrorNone
    }
}

#[cfg(unix)]
fn check_owner(meta: &Metadata) -> bool {
    use std::os::unix::fs::MetadataExt;

    let uid = meta.uid();
    let euid = unsafe { libc::geteuid() };

    uid == euid
}

#[cfg(windows)]
fn check_owner(path: &str) -> bool {
    use std::ptr::null_mut;

    unsafe {
        let psd: *mut PSECURITY_DESCRIPTOR = null_mut();
        let psid_owner: *mut PSID = null_mut();

        if GetNamedSecurityInfoA(
            PCSTR(path.as_ptr()),
            SE_FILE_OBJECT,
            OWNER_SECURITY_INFORMATION,
            Some(psid_owner),
            None,
            None,
            None,
            psd,
        ) != ERROR_SUCCESS
        {
            return false;
        }

        let mut token_handle = HANDLE::default();
        if OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &mut token_handle).is_err() {
            return false;
        }

        let mut token_info_len = 0;
        if GetTokenInformation(token_handle, TokenUser, None, 0, &mut token_info_len).is_err() {
            return false;
        }

        let token_user = libc::malloc(token_info_len as usize);

        if GetTokenInformation(
            token_handle,
            TokenUser,
            Some(token_user),
            token_info_len,
            &mut token_info_len,
        )
        .is_err()
        {
            libc::free(token_user);
            local_free_rs(psd);
            close_handle_rs(token_handle);

            return false;
        }

        let process_sid = (*(token_user as *mut TOKEN_USER)).User.Sid;

        let res = EqualSid(*psd.cast(), process_sid).is_ok();

        libc::free(token_user);
        local_free_rs(psd);
        close_handle_rs(token_handle);

        res
    }
}

#[cfg(windows)]
fn local_free_rs<T>(ptr: *mut T) {
    if !ptr.is_null() {
        unsafe {
            LocalFree(Some(HLOCAL(ptr.cast())));
        }
    }
}

#[cfg(windows)]
fn close_handle_rs(handle: HANDLE) {
    unsafe {
        if CloseHandle(handle).is_err() {
            unimplemented!()
        }
    }
}
