package com.finhealth.airbac.repository;

import com.finhealth.airbac.entity.UserPermissionEntity;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface UserPermissionRepository extends JpaRepository<UserPermissionEntity, Long> {
    List<UserPermissionEntity> findByUserIdAndActiveTrue(String userId);
    List<UserPermissionEntity> findByActiveTrue();
    List<UserPermissionEntity> findByUserId(String userId);
}
