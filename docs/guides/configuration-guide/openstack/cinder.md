---
sidebar_label: Cinder
---

# Cinder

* [Cinder admin guide](https://docs.openstack.org/cinder/latest/admin/index.html)
* [Cinder configuration guide](https://docs.openstack.org/cinder/latest/configuration/index.html)
* [Cinder configuration reference](https://docs.openstack.org/cinder/latest/configuration/block-storage/samples/cinder.conf.html)

## Pure Storage FlashArray

* https://support.everpuredata.com/r/openstack/openstack-02
* [Pure Storage OpenStack (2023.2) Cinder Driver Best Practices](https://support-be.purestorage.com/bundle/Pure_Storage_OpenStack_2023.2_Bobcat_Cinder_Driver_Best_Practices/resource/Pure_Storage_OpenStack_2023.2_Bobcat_Cinder_Driver_Best_Practices.pdf)
* https://github.com/openstack/cinder/blob/master/cinder/volume/drivers/pure.py
* https://docs.openstack.org/cinder/latest/configuration/block-storage/drivers/everpure-driver.html

## Creating images from volumes with `image_upload_use_cinder_backend` (Ceph)

With `image_upload_use_cinder_backend = True`, Cinder does not copy a volume through Glance when an image is created from it, but clones the volume on the Ceph side (copy-on-write) and registers the clone with Glance as a `cinder://` image. This is fast and needs no extra space, but only for volumes uploaded as raw and bare (`openstack image create --volume <volume> --disk-format raw --container-format bare <image>`). Other formats are copied as before.

OSISM does not enable the setting by default, and advises against it unless fast volume-to-image is needed. It is a supported opt-in.

Glance reads a `cinder://` image through the Ceph pool of the volume, with the key of `client.cinder`. Without that key, the image is created but cannot be downloaded, and it gets no hash. From the OSISM release that carries the kolla-ansible change for [this bug](https://bugs.launchpad.net/kolla-ansible/+bug/2024541), Kolla can place the key into the Glance API containers. Two settings are needed together.

```ini title="environments/kolla/files/overlays/cinder/cinder-volume.conf"
[rbd-1]
image_upload_use_cinder_backend = True
```

Use the name of the section of your RBD backend instead of `rbd-1`.

```yaml title="environments/kolla/configuration.yml"
glance_cinder_store_ceph_keyrings: true
```

The keyring has to be in the overlay of Glance in the configuration repository, either for all nodes or per host (`overlays/glance/<hostname>/`):

```console
environments/kolla/files/overlays/glance/ceph.client.cinder.keyring
```

`osism apply copy-ceph-keys` places it there, together with the other keyrings. For a custom cluster or user name, add the file to the `ceph_custom_keys` list of the same playbook, named `<cluster>.client.<user>.keyring`. If the flag is set and the file is missing, `osism apply glance` fails and names both paths. Commit the keyring together with the two settings.

:::warning

With this setting, `glance-api` holds the Ceph key of Cinder, and with it the access to all volumes (and whatever else the capabilities of that key allow), not only to the image clones. Enable it only if you accept that.

:::

Apply both settings, Glance first so that it has the key before Cinder starts to create such images:

```bash
osism apply glance
osism apply cinder
```

### Verification

Create an image from a raw volume and look at it. Within about a minute, `stores` is `cinder` and `os_hash_algo` and `os_hash_value` are set. Saving the image has to work. `osism validate ceph-keys` checks the keyring on every Glance API node as well, see [glance-copies](../../operations-guide/ceph/cephx-key-validation.md#glance-copies).

```bash
openstack image show <image>
openstack image save <image> > /dev/null
```

On every Glance API node, the keyring is in the container:

```bash
docker exec glance_api ls /etc/ceph/
```

Images that were created before the key was available become downloadable once the setting is on. Their hash stays empty, so clients do not verify the integrity of their downloads.

### Migration from an extra Glance backend

If you worked around the problem with an extra, disabled entry in `glance_ceph_backends` with `user: cinder`, remove that entry, set `glance_cinder_store_ceph_keyrings: true` and run `osism apply glance`. The keyring file and its path stay the same.

### Turning it off again

Without the key, every image with `stores=cinder` becomes unreadable. List these images first, and decide for each of them whether to keep the setting or to upload the image again into `rbd`:

```bash
for image in $(openstack image list --all -f value -c ID); do
    stores=$(openstack image show ${image} -f json -c properties | jq -r '.properties.stores')
    case ",${stores}," in
        *,cinder,*) echo "${image} ${stores}" ;;
        ,, | ,null,) echo "${image} unknown" ;;
    esac
done
```

The loop looks at the `stores` property of each image only, and makes one request per image, so it can be slow on a large catalogue. Check images listed as `unknown` by hand: their stores could not be read.

Kolla does not remove the key when the setting is disabled. After the decision, remove the flag, then delete the keyring on every Glance API node and restart the container (disabling the flag alone does not restart it):

```bash
rm /etc/kolla/glance-api/ceph/ceph.client.cinder.keyring
docker restart glance_api
```

With a custom cluster or user name, the file is `<cluster>.client.<user>.keyring`.

Check that it is gone:

```bash
docker exec glance_api ls /etc/ceph/
```

### Key rotation

The keyring is rotated together with `client.cinder`, see the [rotation of cephx keys](../../operations-guide/ceph/cephx-key-rotation.md): `osism apply glance` is applied between `osism apply cinder` and `osism apply nova`.
